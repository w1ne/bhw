import assert from 'node:assert/strict';
import { access, readFile } from 'node:fs/promises';

const packageJson = JSON.parse(await readFile(new URL('../package.json', import.meta.url), 'utf8'));
assert.equal(packageJson.scripts.deploy, 'wrangler pages deploy dist --project-name bhw');

const page = await readFile(new URL('../src/pages/index.astro', import.meta.url), 'utf8');

assert.match(page, /BaseLayout/);
for (const component of ['Navigation', 'Hero', 'Events', 'NewsRecap', 'Jobs', 'Production', 'Join', 'Footer']) {
  assert.match(page, new RegExp(component));
}
assert.doesNotMatch(page, /Gallery|#gallery|Meetup #1 in photos/);
assert.doesNotMatch(page, /Interest/);
assert.doesNotMatch(page, /Hackathon/);

const recap = await readFile(new URL('../src/components/NewsRecap.astro', import.meta.url), 'utf8');
assert.match(recap, /getCollection\('news'\)/);
assert.match(recap, /event-grid/);

const contentConfig = await readFile(new URL('../src/content.config.ts', import.meta.url), 'utf8');
assert.match(contentConfig, /news/);
await assert.rejects(access(new URL('../src/content/config.ts', import.meta.url)));

const article = await readFile(new URL('../src/content/news/meetup-1-build-before-the-hardware-arrives.md', import.meta.url), 'utf8');
assert.match(article, /Build before the hardware arrives/);
assert.match(article, /What we covered/);
assert.match(article, /recap-community-2.webp/);
assert.match(article, /recap-room.webp/);

const hackathon = await readFile(new URL('../src/content/news/agent-control-deck-hackathon.md', import.meta.url), 'utf8');
assert.match(hackathon, /\/images\/hackathon-cover\.webp/);

const newsIndex = await readFile(new URL('../src/pages/news/index.astro', import.meta.url), 'utf8');
assert.match(newsIndex, /getCollection\('news'\)/);
assert.match(newsIndex, /\/news\/\$\{post\.slug\}\//);

const newsArticle = await readFile(new URL('../src/pages/news\/[slug].astro', import.meta.url), 'utf8');
assert.match(newsArticle, /getStaticPaths/);
assert.match(newsArticle, /render\(post\)/);

// The one-off hackathon banner is gone. Join still names hackathons as a
// club activity. The old interest form stays gone.
await assert.rejects(access(new URL('../src/components/Hackathon.astro', import.meta.url)));
await assert.rejects(access(new URL('../src/components/HackathonBanner.astro', import.meta.url)));
await assert.rejects(access(new URL('../src/components/Interest.astro', import.meta.url)));

const nav = await readFile(new URL('../src/components/Navigation.astro', import.meta.url), 'utf8');
assert.match(nav, /href="\/#join"/);
assert.doesNotMatch(nav, /luma\.com/);
assert.match(nav, /Join|Csatlakozz/);
assert.doesNotMatch(nav, /href="\/founding\/"/);
assert.doesNotMatch(nav, />Found</);
assert.match(nav, /mailto:hello@bhw\.hu\?subject=Job%20posting/);
assert.match(nav, /Post a job|Állást hirdetek/);
assert.match(nav, /href="\/services\/#request"/);
assert.match(nav, /Production|Gyártás/);
assert.match(nav, /nav-cta/);
assert.doesNotMatch(nav, /href="\/machines\/"/);
assert.doesNotMatch(nav, /Machines|Gépek/);
assert.doesNotMatch(nav, /nav-toggle/);
assert.doesNotMatch(nav, /aria-expanded/);
assert.doesNotMatch(nav, /is-open|nav-open/);
assert.doesNotMatch(nav, /href="\/#jobs"/);
assert.doesNotMatch(nav, /href="\/#what"/);
assert.doesNotMatch(nav, /href="\/#events"/);
assert.doesNotMatch(nav, /href="\/news\/"/);
assert.doesNotMatch(nav, /hackathon/i);

const join = await readFile(new URL('../src/components/Join.astro', import.meta.url), 'utf8');
assert.match(join, /hackathons/i);
assert.match(join, /help on hardware projects/i);
assert.doesNotMatch(join, /luma\.com/);
assert.match(join, /id="join"/);
assert.match(join, /id="joinform"/);
assert.match(join, /name="name"/);
assert.match(join, /name="email"/);
assert.match(join, /name="bhw_hp"/);
assert.match(join, /fetch\('\/api\/join'/);
assert.match(join, /action="\/api\/join"/);
assert.match(join, /mailto:hello@bhw\.hu/);
assert.match(join, /Join the association/);
assert.match(join, /\/images\/join\.webp/);
assert.match(join, /\/images\/join-2\.webp/);
assert.match(join, /\/images\/hackathon-cover\.webp/);
assert.match(join, /decoding="async"/);
assert.match(join, /data-carousel/);
assert.match(join, /join-col/);
assert.match(join, /setInterval/);
assert.match(join, /Priority access to events and workshops/);
assert.match(join, /Member pricing for fabrication/);
assert.match(join, /Discord/);
assert.match(join, /vote on decisions/);
assert.match(join, /Sponsorships and investments/);
assert.doesNotMatch(join, /No payment/i);
assert.doesNotMatch(join, /Nincs fizetés/i);
assert.match(join, /egyesület/i);
assert.doesNotMatch(join, /href="\/founding\/"/);
assert.doesNotMatch(join, /founding member/i);
assert.doesNotMatch(join, /name="dues"/);
assert.doesNotMatch(join, /name="notes"/);
assert.doesNotMatch(join, /name="consent"/);

// Jobs board: static catalog in public/jobs.json, rendered by Jobs.astro.
const jobs = await readFile(new URL('../src/components/Jobs.astro', import.meta.url), 'utf8');
assert.match(jobs, /id="jobs"/);
assert.match(jobs, /EXPIRY_DAYS = 45/);
assert.match(jobs, /fetch\('\/jobs\.json'\)/);
assert.match(jobs, /mailto:hello@bhw\.hu/);

const jobsData = JSON.parse(await readFile(new URL('../public/jobs.json', import.meta.url), 'utf8'));
assert.ok(Array.isArray(jobsData));

// Machines feature removed: no page, no catalog, no nav.
await assert.rejects(access(new URL('../src/pages/machines.astro', import.meta.url)));
await assert.rejects(access(new URL('../public/machines.json', import.meta.url)));

// The signup endpoint is read-only now: export what was collected, accept nothing new.
const fn = await readFile(new URL('../functions/api/interest.js', import.meta.url), 'utf8');
assert.match(fn, /onRequestGet/);
assert.doesNotMatch(fn, /onRequestPost/);
assert.match(fn, /\[\=\+\\-@\\t\\r\]/);

const joinFn = await readFile(new URL('../functions/api/join.js', import.meta.url), 'utf8');
assert.match(joinFn, /onRequestPost/);
assert.match(joinFn, /onRequestGet/);
assert.match(joinFn, /env\.JOIN\b/);
assert.match(joinFn, /JOIN_TOKEN/);
assert.match(joinFn, /data\.bhw_hp/);
assert.match(joinFn, /list_complete/);
assert.match(joinFn, /\[\=\+\\-@\\t\\r\]/);
assert.match(joinFn, /join:\$\{email\.toLowerCase\(\)\}/);
assert.match(joinFn, /lib\/mail\.js/);

await assert.rejects(access(new URL('../docs/superpowers', import.meta.url)));

const whatWeDo = await readFile(new URL('../src/components/WhatWeDo.astro', import.meta.url), 'utf8');
assert.equal((whatWeDo.match(/class="card"/g) ?? []).length, 3);
assert.match(whatWeDo, /Firmware engineering/);
assert.match(whatWeDo, /Product, hardware &amp; CAD/);
assert.match(whatWeDo, /Project discussions/);
assert.doesNotMatch(whatWeDo, /Digital twins/);

const layout = await readFile(new URL('../src/layouts/BaseLayout.astro', import.meta.url), 'utf8');
assert.match(layout, /bhw-lang/);
assert.match(layout, /data-set/);

// Production services: one page, one intake, files in R2 only.
const services = await readFile(new URL('../src/pages/services.astro', import.meta.url), 'utf8');
assert.match(services, /BaseLayout/);
assert.match(services, /class="en"/);
assert.match(services, /class="hu"/);
assert.match(services, /fetch\('\/api\/upload'/);
assert.match(services, /fetch\('\/api\/request'/);
assert.doesNotMatch(services, /href="\/machines\/"/);
assert.doesNotMatch(services, /See machines/);
assert.match(services, /id="jobform"/);
assert.doesNotMatch(services, /process-tiles/);
assert.doesNotMatch(services, /Choose a service/);
assert.doesNotMatch(services, /How it works/);
assert.match(services, /price-table/);
assert.match(services, /id="request"/);
assert.match(services, /id="prices"/);
assert.match(services, /name="name"/);
assert.match(services, /name="email"/);
assert.match(services, /name="application"/);
assert.match(services, /name="files"/);
assert.doesNotMatch(services, /name="budget"/);
assert.doesNotMatch(services, /name="material"/);
assert.doesNotMatch(services, /name="quantity"/);
assert.doesNotMatch(services, /name="timeline"/);
assert.doesNotMatch(services, /name="org"/);
assert.doesNotMatch(services, /name="entry"/);

assert.match(nav, /href="\/services\/#request"/);
assert.match(nav, /Production|Gyártás/);

const production = await readFile(new URL('../src/components/Production.astro', import.meta.url), 'utf8');
assert.match(production, /href="\/services\/#request"/);
assert.doesNotMatch(production, /href="\/services\/#prices"/);
assert.doesNotMatch(production, /href="\/machines\/"/);
assert.match(production, /class="en"/);
assert.match(production, /class="hu"/);

const footer = await readFile(new URL('../src/components/Footer.astro', import.meta.url), 'utf8');
assert.doesNotMatch(footer, /href="\/founding\/"/);
assert.match(footer, /href="\/services\/"/);
assert.doesNotMatch(footer, /href="\/machines\/"/);
assert.doesNotMatch(footer, /Machines|Gépek/);
assert.match(footer, /href="\/#events"/);
assert.match(footer, /href="\/news\/"/);
assert.match(footer, /href="\/#jobs"/);
assert.doesNotMatch(footer, /koamtachi/);
assert.match(footer, /Want to be a partner\? Drop a message to/);
assert.match(footer, /Partner szeretnél lenni\?/);

const request = await readFile(new URL('../functions/api/request.js', import.meta.url), 'utf8');
assert.match(request, /onRequestPost/);
assert.doesNotMatch(request, /onRequestGet/);

const upload = await readFile(new URL('../functions/api/upload.js', import.meta.url), 'utf8');
assert.match(upload, /onRequestPost/);
const permitList = upload.slice(upload.indexOf('const EXT = new Set(['), upload.indexOf(']);', upload.indexOf('const EXT')));
assert.ok(!/gcode/i.test(permitList), 'the upload permit list must not accept gcode');

const globalCss = await readFile(new URL('../src/styles/global.css', import.meta.url), 'utf8');
assert.doesNotMatch(globalCss, /nav-toggle/);
assert.doesNotMatch(globalCss, /\.nav\.is-open/);
assert.doesNotMatch(globalCss, /nav-open/);
assert.doesNotMatch(globalCss, /machine-grid|machine-card/);
assert.match(globalCss, /nav-cta/);
assert.match(globalCss, /prod-actions/);


const hero = await readFile(new URL('../src/components/Hero.astro', import.meta.url), 'utf8');
assert.match(hero, /href="\/events\/komatachi-so101-dec-2026\/"/);
assert.match(hero, /Open the robot workshop guide/);
assert.doesNotMatch(hero, /Join the next meetup/);
assert.doesNotMatch(hero, /href="\/machines\/"/);


for (const path of [
  '../src/pages/services.astro',
  '../src/components/Production.astro',
  '../src/components/Hero.astro',
  '../src/components/Navigation.astro',
  '../src/components/Footer.astro',
]) {
  const body = await readFile(new URL(path, import.meta.url), 'utf8');
  assert.doesNotMatch(body, /Not a CO₂ workshop laser/i);
  assert.doesNotMatch(body, /Not a walk-in self-serve machine/i);
  assert.doesNotMatch(body, /Hard specs below/i);
  assert.doesNotMatch(body, /No walk-in; club jobs only/i);
  assert.doesNotMatch(body, /Nem CO₂-s műhelylézer/);
  assert.doesNotMatch(body, /Nem önkiszolgáló/);
  assert.doesNotMatch(body, /Kemény specifikáció/);
  assert.doesNotMatch(body, /Nincs önkiszolgálás; csak klubmunkák/);
}


// /founding/ is the same association offer as the homepage Join section.
const foundingPage = await readFile(new URL('../src/pages/founding.astro', import.meta.url), 'utf8');
assert.match(foundingPage, /BaseLayout/);
assert.match(foundingPage, /<Join/);
assert.doesNotMatch(foundingPage, /name="dues"/);
assert.doesNotMatch(foundingPage, /name="consent"/);
assert.doesNotMatch(foundingPage, /alapítvány/i);
assert.doesNotMatch(foundingPage, /\bfoundation\b/i);

const foundingFn = await readFile(new URL('../functions/api/founding.js', import.meta.url), 'utf8');
assert.match(foundingFn, /onRequestPost/);
assert.match(foundingFn, /onRequestGet/);
assert.match(foundingFn, /from ["']\.\/join\.js["']/);

const joinMail = await readFile(new URL('../functions/api/join.js', import.meta.url), 'utf8');
assert.match(joinMail, /Wants to join the association/);

console.log('site contract passed');

// Pitch section: homepage card after Events, /pitch/ page, /api/pitch intake.
assert.match(page, /<Events \/><Pitch \/>/);
const pitchCard = await readFile(new URL('../src/components/Pitch.astro', import.meta.url), 'utf8');
assert.match(pitchCard, /href="\/pitch\/#founder"/);
assert.match(pitchCard, /href="\/pitch\/#investor"/);
assert.match(pitchCard, /Every month we pick 2–3 teams/);
assert.match(pitchCard, /Havonta 2–3 csapatot/);
const pitchPage = await readFile(new URL('../src/pages/pitch.astro', import.meta.url), 'utf8');
for (const id of ['founder', 'investor', 'founderform', 'investorform']) assert.match(pitchPage, new RegExp(`id="${id}"`));
assert.equal((pitchPage.match(/class="step"/g) || []).length, 8);
assert.equal((pitchPage.match(/action="\/api\/pitch"/g) || []).length, 2);
assert.equal((pitchPage.match(/name="bhw_hp"/g) || []).length, 2);
for (const t of ['&lt;€25k', '€25–100k', '€100–500k', '€500k+']) assert.ok(pitchPage.includes(t.replace('&lt;', '<')));
assert.match(pitchPage, /name="judge"/);
assert.match(pitchPage, /BHW is a community, not an investor or broker/);
assert.match(pitchPage, /We only make introductions/);
for (const word of [/investment opportunit/i, /\breturns\b/i, /\bROI\b/, /guaranteed/i, /we fund/i, /syndicate/i, /co-invest/i, /befektetési lehetőség/i, /hozam/i, /garantált/i]) {
  assert.doesNotMatch(pitchPage + pitchCard, word);
}
const pitchFn = await readFile(new URL('../functions/api/pitch.js', import.meta.url), 'utf8');
assert.match(pitchFn, /env\.JOIN\.put/);
assert.match(pitchFn, /`pitch:\$\{kind\}:/);
assert.match(pitchFn, /send\(env, OPS/);
assert.match(pitchFn, /bhw_hp/);
assert.match(pitchFn, /status: 303/);

// Behaviour: run the function against a fake KV.
{
  // lib/mail.js needs cloudflare:sockets, so stub send() and load the source as a data: module.
  const src = pitchFn.replace(/^import .*mail\.js";$/m, 'const OPS = "ops@test"; const send = async () => {};');
  const { onRequestPost } = await import('data:text/javascript,' + encodeURIComponent(src));
  const store = new Map();
  const env = { JOIN: { put: async (k, v) => store.set(k, v) } };
  const call = (body) => onRequestPost({ env, waitUntil: () => {}, request: new Request('https://bhw.hu/api/pitch', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }) });
  let r = await call({ kind: 'founder', name: 'A', email: 'a@b.co', what: 'A robot', consent: 'on', needs: ['investment', 'feedback'] });
  assert.equal(r.status, 200);
  assert.deepEqual(JSON.parse(store.get('pitch:founder:a@b.co')).needs, ['investment', 'feedback']);
  assert.equal((await call({ kind: 'founder', name: 'A', email: 'a@b.co', what: 'x' })).status, 400);
  assert.equal((await call({ kind: 'investor', name: 'A', email: 'bad', consent: 'on' })).status, 400);
  assert.equal((await call({ kind: 'nope', name: 'A', email: 'a@b.co' })).status, 400);
  const before = store.size;
  assert.equal((await call({ kind: 'investor', bhw_hp: 'x', name: 'A', email: 'a@b.co', consent: 'on' })).status, 200);
  assert.equal(store.size, before);
  const fd = new FormData(); fd.set('kind', 'investor'); fd.set('name', 'I'); fd.set('email', 'i@v.c'); fd.set('consent', 'on');
  r = await onRequestPost({ env, waitUntil: () => {}, request: new Request('https://bhw.hu/api/pitch', { method: 'POST', body: fd }) });
  assert.equal(r.status, 303);
  assert.equal(r.headers.get('location'), '/pitch/?sent=investor#sent');
  assert.ok(store.has('pitch:investor:i@v.c'));
}

// Public member-project gallery uses reviewed data and bilingual, first-party images.
const projectsData = JSON.parse(await readFile(new URL('../src/data/memberProjects.json', import.meta.url), 'utf8'));
assert.ok(Array.isArray(projectsData) && projectsData.length >= 1);
const slugs = new Set();
for (const project of projectsData) {
  assert.ok(!slugs.has(project.slug), 'project slugs must be unique');
  slugs.add(project.slug);
  assert.match(project.site, /^https:\/\//);
  assert.ok(project.name && project.creator && project.published);
  assert.ok(project.summary?.en && project.summary?.hu);
  assert.ok(project.description?.en && project.description?.hu);
  assert.ok(project.features?.length >= 2);
  assert.ok(project.imageCaption?.en && project.imageCaption?.hu, 'project image caption must be bilingual');
  assert.ok(project.secondary?.title?.en && project.secondary?.title?.hu, 'project secondary heading must be bilingual');
  assert.ok(project.secondary?.body?.en && project.secondary?.body?.hu, 'project secondary body must be bilingual');
  assert.ok(project.secondary?.caption?.en && project.secondary?.caption?.hu, 'project screenshot caption must be bilingual');
  if (project.secondaryLink) assert.ok(project.secondaryLink.url.startsWith('https://'));
  assert.match(project.image, /^\/images\/projects\//);
  assert.match(project.secondaryImage, /^\/images\/projects\//);
  await access(new URL('../public' + project.image, import.meta.url));
  await access(new URL('../public' + project.secondaryImage, import.meta.url));
}
const memberProjects = await readFile(new URL('../src/components/MemberProjects.astro', import.meta.url), 'utf8');
assert.match(memberProjects, /member-projects/);
assert.match(memberProjects, /others.map/, 'homepage should show more than the first published project');
assert.ok(projectsData.some((project) => project.slug === 'agentplaybooks'), 'AgentPlaybooks in gallery');
assert.ok(projectsData.some((project) => project.slug === 'labwired'), 'LabWired in gallery');
assert.match(page, /<MemberProjects/);
const projectsPage = await readFile(new URL('../src/pages/projects/index.astro', import.meta.url), 'utf8');
assert.match(projectsPage, /memberProjects.json/);
assert.match(projectsPage, /project-submit/);
const projectDetail = await readFile(new URL('../src/pages/projects/[slug].astro', import.meta.url), 'utf8');
assert.match(projectDetail, /getStaticPaths/);
assert.match(projectDetail, /project.features.map/);
assert.match(nav, /href="\/projects\/"/);
assert.match(footer, /href="\/projects\/"/);

// Practical sponsorship is separate from investment introductions and has a
// functioning request form (not a promise of an open funding program).
const supportHome = await readFile(new URL('../src/components/Support.astro', import.meta.url), 'utf8');
const supportPage = await readFile(new URL('../src/pages/support.astro', import.meta.url), 'utf8');
const supportFn = await readFile(new URL('../functions/api/support.js', import.meta.url), 'utf8');
assert.match(page, /<Pitch \/><Support \/>/);
assert.match(nav, /href="\/support\/"/);
assert.match(footer, /href="\/support\/"/);
for (const pageText of [supportHome, supportPage]) {
  assert.match(pageText, /class="en"/);
  assert.match(pageText, /class="hu"/);
  assert.match(pageText, /Haven Budapest/);
  assert.match(pageText, /conference ticket/i);
}
assert.match(supportPage, /action="\/api\/support"/);
assert.match(supportPage, /method="post"/);
assert.match(supportPage, /href="\/pitch\/#founder"/);
assert.match(supportPage, /name="consent" required/);
assert.match(supportPage, /Support is not guaranteed|guaranteed stipend|cannot promise support/);
assert.match(supportFn, /env\.JOIN\.put/);
assert.match(supportFn, /expirationTtl/);
assert.match(supportFn, /send\(env, OPS/);
assert.doesNotMatch(supportFn, /onRequestGet/);
{
  const src = supportFn.replace(/^import .*mail\.js";$/m, 'const OPS = "ops@test"; const send = async () => {};');
  const { onRequestPost } = await import('data:text/javascript,' + encodeURIComponent(src));
  const records = new Map();
  const env = { JOIN: { put: async (key, value, options) => records.set(key, { record: JSON.parse(value), options }) } };
  const valid = {
    name: 'Maker', email: 'builder@example.com', project: 'A small robot',
    category: 'tickets', help: 'A conference pass to demo the robot', consent: 'on'
  };
  const call = (body) => onRequestPost({
    env, waitUntil: () => {},
    request: new Request('https://bhw.hu/api/support', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }),
  });
  let res = await call(valid);
  assert.equal(res.status, 200);
  assert.equal((await res.json()).ok, true);
  assert.equal(records.size, 1);
  const [{ record, options }] = [...records.values()];
  assert.equal(record.email, valid.email);
  assert.equal(record.category, 'tickets');
  assert.equal(options.expirationTtl, 365 * 24 * 60 * 60);
  assert.equal((await call({ ...valid, consent: '' })).status, 400);
  assert.equal((await call({ ...valid, category: 'loan' })).status, 400);
  assert.equal((await call({ ...valid, link: 'javascript:bad()' })).status, 400);
  assert.equal((await call({ ...valid, email: 'invalid' })).status, 400);
  assert.equal((await call({ ...valid, bhw_hp: 'bot' })).status, 200);
  assert.equal(records.size, 1);
  const form = new FormData();
  for (const [key, value] of Object.entries({ ...valid, email: 'second@example.com' })) form.set(key, value);
  res = await onRequestPost({ env, waitUntil: () => {}, request: new Request('https://bhw.hu/api/support', { method: 'POST', body: form }) });
  assert.equal(res.status, 303);
  assert.equal(res.headers.get('location'), '/support/?sent=1#sent');
  assert.equal(records.size, 2);
}
