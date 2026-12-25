#!/usr/bin/env node
/**
 * Replace the template's 404 page with one in the cloned site's own design.
 *
 * Next.js exports out/404.html from the FFC template (FFC header and footer,
 * "Awaiting information" placeholders, root-path styles). GitHub Pages serves
 * that file for any missing URL, so a visitor who mistypes an address lands on
 * a page that looks like another organization's.
 *
 * The new page reuses the clone's home page as the shell, with the live site's
 * own 404 wording. 404.html is served at whatever depth the missing URL had,
 * so the clone's document-relative links are pinned with a <base> tag chosen
 * in the browser: the repo path on the github.io preview, "/" on the custom
 * domain, so one build serves both (see build404 for how).
 *
 *   node scripts/ffc-site-404.mjs [outDir]       (default: out)
 */
import { existsSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { clearCurrentMenuItem, contentRegion } from './ffc-wrap-policy-pages.mjs'

export const NOT_FOUND_MARKER = 'ffc-site-404'
const REPO_PATH = '/FFC-EX-ptuganda.org/'

// With onDomain (public/CNAME is there, so the site is built for the domain's
// root) the base is always "/" and the page can be plain HTML, which search
// engines and visitors without scripts can read too.
export function build404(shellHtml, onDomain = false) {
  const shell = String(shellHtml)
  const region = contentRegion(shell)
  if (!region) return null
  const block =
    `<div id="${NOT_FOUND_MARKER}" style="max-width:860px;margin:80px auto;padding:0 20px;` +
    `text-align:center;line-height:1.7"><h1>404</h1>` +
    `<p>This page could not be found.</p>` +
    `<p><a class="et_pb_button" href="./" style="display:inline-block;` +
    `background:#1e73be;color:#ffffff;border-radius:3px;padding:.6em 1.4em;` +
    `text-decoration:none">Back to the home page</a></p></div>`
  let out = shell.slice(0, region[0]) + block + shell.slice(region[1])
  out = out.replace(
    /<title[^>]*>[\s\S]*?<\/title>/i,
    () => '<title>Page not found – Peace Together Uganda</title>'
  )
  out = out.replace(/<link\b[^>]*rel=["']canonical["'][^>]*>/gi, '')
  out = out.replace(/<link\b[^>]*rel=["']shortlink["'][^>]*>/gi, '')
  out = out.replace(
    /<meta\b[^>]*(?:property|name)=["'](?:og|twitter):(?:url|title|description)["'][^>]*>/gi,
    ''
  )
  out = out.replace(/<meta\b[^>]*name=["']description["'][^>]*>/gi, '')
  // 404.html is served at whatever path was missing, so its relative URLs
  // need a <base>, and the right base depends on the host: the repo path on
  // the github.io preview, "/" on the custom domain. The build cannot know
  // which (public/CNAME is present before cutover too), so the browser picks.
  // A script-written <base> alone is not enough: the preload scanner fetches
  // every relative stylesheet and script in the markup BEFORE the script runs
  // (18 failed requests per 404). So the whole document after <head> is
  // written by the same script, where the scanner cannot see it.
  out = clearCurrentMenuItem(out)
  const head = /<head(\s[^>]*)?>/i.exec(out)
  if (!head) return null
  const cut = head.index + head[0].length
  if (onDomain) {
    return (
      out.slice(0, cut) + '<meta name="robots" content="noindex"><base href="/">' + out.slice(cut)
    )
  }
  const rest = JSON.stringify(out.slice(cut))
    .replace(/<\//g, '<\\/')
    .replace(/<!--/g, '<\\!--')
    .replace(/\u2028/g, '\\u2028')
    .replace(/\u2029/g, '\\u2029')
  out =
    out.slice(0, cut) +
    '<meta name="robots" content="noindex">' +
    `<script>document.write('<base href="' + (/\\.github\\.io$/.test(location.hostname) ? ` +
    `'${REPO_PATH}' : '/') + '">' + ${rest})</script>` +
    '<noscript><h1>404</h1><p>This page could not be found.</p></noscript>'
  return out
}

export function writeSite404(outDir) {
  const shellPath = join(outDir, 'index.html')
  if (!existsSync(shellPath)) return []
  const page = build404(readFileSync(shellPath, 'utf8'), existsSync(join(outDir, 'CNAME')))
  if (!page) return []
  const written = []
  const p = join(outDir, '404.html')
  if (existsSync(p)) {
    writeFileSync(p, page)
    written.push('404.html')
  }
  // Next also exports 404/index.html and _not-found/index.html. Pages serves
  // those as ordinary 200 pages (the second one is the FFC template's), so a
  // missing URL would have two indexable twins. GitHub Pages only needs
  // 404.html.
  for (const dir of ['404', '_not-found']) {
    const d = join(outDir, dir)
    if (existsSync(d)) {
      rmSync(d, { recursive: true, force: true })
      written.push(`-${dir}/`)
    }
  }
  return written
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const done = writeSite404(resolve(process.argv[2] || 'out'))
  console.log(
    `[ffc-site-404] ${done.length ? done.join(', ') : 'nothing'} replaced with the site's own 404`
  )
}
