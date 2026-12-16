import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import MarkdownIt from 'markdown-it';
import * as yaml from 'js-yaml';

const parser = new MarkdownIt({html:true});
// Inspect disallowed URL schemes too; this checker never renders or opens links.
parser.validateLink = () => true;

function headings(text) {
  const tokens = parser.parse(text, {});
  const seen = new Set();
  for (let i=0; i<tokens.length; i++) {
    if (tokens[i].type !== 'heading_open') continue;
    const content = (tokens[i+1].children || [])
      .filter(t => ['text','code_inline'].includes(t.type)).map(t=>t.content).join('');
    const base = content.toLowerCase().replace(/[^\p{L}\p{M}\p{N}_\- ]/gu,'').replace(/ /g,'-');
    let slug=base, n=0;
    while (seen.has(slug)) slug=base+'-'+(++n);
    seen.add(slug);
  }
  return seen;
}

export function checkMarkdown(root, files) {
  root=fs.realpathSync(root);
  const errors=[];
  let checked=0;
  for (const file of files) {
    const absolute=path.resolve(root,file);
    const tokens=parser.parse(fs.readFileSync(absolute,'utf8'),{});
    for (const parent of tokens) {
      for (const token of parent.children || []) {
        const url=token.attrGet('href') || token.attrGet('src');
        if (!url || /^(https?:|mailto:)/i.test(url)) continue;
        if (/^[a-z][a-z0-9+.-]*:/i.test(url) || url.startsWith('//')) {
          errors.push(`${file}: unsupported local URL ${url}`); continue;
        }
        checked++;
        try {
          const [rawPath,rawFragment] = url.split('#',2);
          const pathname=decodeURIComponent(rawPath.split('?',1)[0]);
          const target=pathname ? path.resolve(path.dirname(absolute),pathname) : absolute;
          const relative=path.relative(root,target);
          if (relative==='..' || relative.startsWith('..'+path.sep) || path.isAbsolute(relative)) {
            errors.push(`${file}: link leaves repository: ${url}`); continue;
          }
          if (!fs.existsSync(target)) {
            errors.push(`${file}: missing local target ${url}`); continue;
          }
          let cursor=root;
          for (const part of relative.split(path.sep).filter(Boolean)) {
            if (!fs.readdirSync(cursor).includes(part)) {
              errors.push(`${file}: path case differs from disk: ${url}`); break;
            }
            cursor=path.join(cursor,part);
          }
          const resolved=path.relative(root,fs.realpathSync(target));
          if (resolved==='..' || resolved.startsWith('..'+path.sep) || path.isAbsolute(resolved)) {
            errors.push(`${file}: linked target redirects outside repository: ${url}`); continue;
          }
          if (rawFragment && target.endsWith('.md') &&
              !headings(fs.readFileSync(target,'utf8')).has(decodeURIComponent(rawFragment))) {
            errors.push(`${file}: missing heading ${url}`);
          }
        } catch (error) { errors.push(`${file}: invalid link ${url}: ${error.message}`); }
      }
    }
  }
  return {checked,errors};
}

export function checkWorkflow(workflow) {
  const errors=[];
  if (!workflow?.name || !workflow.on || !workflow.jobs) errors.push('missing name, triggers or jobs');
  const triggers=Array.isArray(workflow.on) ? workflow.on : Object.keys(workflow.on || {});
  if (triggers.includes('pull_request_target')) errors.push('privileged PR trigger requires separate security review');
  if (workflow.permissions?.contents !== 'read') errors.push('expected read-only contents permission');
  for (const [name,job] of Object.entries(workflow.jobs || {})) {
    if (!(job['timeout-minutes'] > 0)) errors.push(`${name}: missing timeout`);
    for (const step of job.steps || []) {
      if (step.uses && !step.uses.startsWith('./') && !/^[\w.-]+\/[\w./-]+@[0-9a-f]{40}$/.test(step.uses)) {
        errors.push(`${name}: action is not pinned to a full commit: ${step.uses}`);
      }
      if (step.uses?.startsWith('actions/checkout@') && step.with?.['persist-credentials'] !== false) {
        errors.push(`${name}: checkout must not persist credentials`);
      }
    }
  }
  return errors;
}

function main() {
  const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
  const config=JSON.parse(fs.readFileSync(path.join(root,'.markdownlint-cli2.jsonc'),'utf8'));
  const files=[...new Set(config.globs.flatMap(pattern=>[...fs.globSync(pattern,{cwd:root})]))].sort();
  const result=checkMarkdown(root,files);
  for (const file of fs.globSync('.github/**/*.yml',{cwd:root})) {
    const data=yaml.load(fs.readFileSync(path.join(root,file),'utf8'));
    if (file.replaceAll('\\','/').startsWith('.github/workflows/')) {
      result.errors.push(...checkWorkflow(data).map(error=>`${file}: ${error}`));
    } else if (data?.body) {
      if (!data.name || !data.description || !Array.isArray(data.body)) result.errors.push(`${file}: invalid issue form`);
      const ids=data.body.map(field=>field.id).filter(Boolean);
      if (new Set(ids).size!==ids.length) result.errors.push(`${file}: duplicate issue-form field ID`);
    }
  }
  if (result.errors.length) {
    console.error(result.errors.join('\n'));
    return 1;
  }
  console.log(`Checked ${files.length} maintained Markdown files, ${result.checked} local links and GitHub YAML metadata.`);
  console.log('Remote URLs are not fetched; this check does not validate GitHub settings or hosted execution.');
  return 0;
}

if (process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  process.exitCode=main();
}
