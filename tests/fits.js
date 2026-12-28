// Runs inside site/index.html. Goes through every screen in the window as it is now, and returns what does not fit.
function whatDoesNotFit() {
  const problems = [];
  const box = e => e.getBoundingClientRect();
  const name = e => `"${e.textContent.trim().slice(0, 24)}"`;
  const hit = (a, b, slack) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > slack && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > slack;
  const look = screen => {
    const say = what => problems.push(`${innerWidth}x${innerHeight} ${screen}: ${what}`);
    const all = [...document.querySelectorAll("#top a, #panel h1, #panel h2, #panel p:not(.big), .big b, .big span, .talk div, .speed, #labels > :not(.grip), .grip span, #foot h1, #foot p, #foot button, #foot a, #foot b, #foot .legend span, #dock button, #dock a")]
      .filter(e => !e.classList.contains("hidden") && !(e.tagName === "B" && e.closest("a")) && box(e).width > 1 && getComputedStyle(e).visibility !== "hidden");
    const scroller = getComputedStyle(document.querySelector(`#dock [data-of=${page}]`) || dock).overflowX === "auto";
    for (const e of all) {
      const r = box(e), inMenu = dock.contains(e), range = document.createRange();
      range.selectNodeContents(e);
      const rows = [...range.getClientRects()].filter(q => q.width > 1).sort((a, b) => a.top - b.top);
      let lines = 0, end = -1e9; // smaller words on the same line begin lower
      for (const q of rows) if (q.top > end - 4) { lines++; end = q.bottom; }
      const widest = Math.max(...rows.map(q => q.right)) - Math.min(...rows.map(q => q.left));
      const texts = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
      if (e.matches("h1, h2")) for (let t; t = texts.nextNode();) for (const {0: word, index} of t.data.matchAll(/\w+-\w+/g)) {
        range.setStart(t, index); range.setEnd(t, index + word.length);
        if (new Set([...range.getClientRects()].map(q => Math.round(q.top))).size > 1) say(`${word} is broken in two`);
      }
      if (lines > 2 && widest < 130) say(`${name(e)} is squeezed into ${lines} lines`);
      if (!(inMenu && scroller) && (r.left < 0 || r.right > innerWidth + 0.5 || r.bottom > innerHeight + 0.5)) say(`${name(e)} is cut off`);
      if (!e.closest("#top") && r.top < topBar) say(`${name(e)} is under the bar at the top`);
    }
    const boxes = all.map(box);
    all.forEach((a, i) => all.forEach((b, j) => {
      if (j > i && hit(boxes[i], boxes[j], 2) && !a.contains(b) && !b.contains(a)) say(`${name(a)} is on top of ${name(b)}`);
    }));
    const placed = [...Array(N).keys()].filter(i => (wait[i] >= 0 || held[i]) && to[i] === PLACE).map(i => ({left: nx[i] - ST, right: nx[i] + ST, top: ny[i] - ST, bottom: ny[i] + ST}));
    all.forEach((e, i) => { if (!e.closest(".grip") && placed.some(p => hit(p, boxes[i], 1.5))) say(`beads are on top of ${name(e)}`); });
    if (placed.some(p => p.left < 0 || p.right > innerWidth || p.bottom > floor)) say("beads are cut off");
    if (ST < 1.8) say(`beads are only ${ST.toFixed(1)} px`);
  };
  // How it was tested: the steps lie apart, with their words inside them.
  const lookAtSetup = name => {
    const say = what => problems.push(`${innerWidth}x${innerHeight} setup of ${name}: ${what}`);
    const steps = [...document.querySelectorAll(`#end [data-of=${name}] :is(.path > li, h2, p:not(li p))`)], places = steps.map(box);
    steps.forEach((step, i) => {
      if (step.matches(".step") && places[i].width < 170) say(`step ${i} is only ${Math.round(places[i].width)} px wide`);
      if (places.some((p, j) => j > i && hit(places[i], p, 0))) say(`step ${i} is on top of another`);
      for (const e of step.children) if (box(e).right > places[i].right || box(e).bottom > places[i].bottom || e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 1) say(`the words of step ${i} stick out`);
    });
    for (const label of document.querySelectorAll(`#end [data-of=${name}] .way b`)) if (box(label).height > 32) say(`${label.textContent} is broken in two`);
    if (document.documentElement.scrollWidth > innerWidth) say("the page scrolls sideways");
    const signature = document.querySelector("#end footer"), sign = box(signature);
    if (sign.left < 0 || sign.right > innerWidth || sign.height > 50) say("the signature does not fit on its line");
    if ([...places, box(document.querySelector(`#end [data-of=${name}] .onward`))].some(p => hit(p, sign, 0))) say("the signature is on top of something");
  };
  // The summary: every row in one piece, and nothing on top of anything else.
  const lookAtSummary = of => {
    const say = what => problems.push(`${innerWidth}x${innerHeight} summary of ${of}: ${what}`);
    const parts = [...document.querySelectorAll("#start :is(.row, .heads) > *, #start :is(h2, p, small, .ways-in > *, footer)")].filter(e => e.checkVisibility());
    const boxes = parts.map(box);
    parts.forEach((a, i) => {
      if (boxes[i].left < 0 || boxes[i].right > innerWidth + 0.5) say(`${name(a)} is cut off`);
      if (a.matches(":is(.row, .heads) > :not(svg), .ways-in > *, .found small") && a.getClientRects().length && boxes[i].height > (a.matches(".ways-in > *") ? 52 : 28)) say(`${name(a)} is broken in two`);
      parts.forEach((b, j) => { if (j > i && hit(boxes[i], boxes[j], 0.5)) say(`${name(a)} is on top of ${name(b)}`); });
    });
    for (const links of document.querySelectorAll("#start .ways-in"))
      if (new Set([...links.children].map(a => Math.round(box(a).top))).size > 1) say("its links are not on one line");
    if (document.documentElement.scrollWidth > innerWidth) say("the page scrolls sideways");
  };
  for (const [name, screens] of Object.entries(PAGES)) screens.forEach((screen, at) => {
    turnTo(name, at);
    if (at === 0) resize(); else show(view, "place");
    look(screen);
    if (screen === "guess") for (const n of [0, 90, 140, 145, 500]) { fill(n); check(); look(`guess of ${n}`); }
    if (screen === "setup") D.people.forEach((person, k) => { meet(k); look(`setup as ${person.name}`); });
    if (screen === GAME) for (const k of D.roles.keys()) { be(k); askAll(); look(`game as ${D.roles[k][0]}`); }
    if (LAST && at === LAST) { turnTo(name, -1); lookAtSummary(name); turnTo(name, LAST + 1); lookAtSetup(name); }
  });
  return [...new Set(problems)];
}
