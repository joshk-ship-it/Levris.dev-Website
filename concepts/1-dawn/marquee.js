/* Levris concepts: the "Tools we build with" strip scrolls left -> right forever.
   The list in the HTML holds each tool once; this repeats it enough to fill the
   width, then doubles it so the loop is seamless. Hover pauses it (CSS). */

(() => {
  const clone = (li) => {
    const c = li.cloneNode(true);
    c.setAttribute('aria-hidden', 'true');
    return c;
  };

  document.querySelectorAll('[data-marquee]').forEach((box) => {
    const track = box.querySelector('.marquee__track');
    if (!track) return;
    const set = [...track.children];

    const build = () => {
      track.replaceChildren(...set);
      const setW = track.getBoundingClientRect().width;
      if (!setW) return;
      const copies = Math.max(1, Math.ceil(box.clientWidth / setW));
      for (let i = 1; i < copies; i++) set.forEach((li) => track.append(clone(li)));
      [...track.children].forEach((li) => track.append(clone(li)));   // second, identical half
      track.style.setProperty('--marquee-dur', `${(setW * copies) / 38}s`); // ~38px per second
      box.classList.add('is-ready');
    };

    build();
    if (document.fonts) document.fonts.ready.then(build);
    let t;
    window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(build, 200); });
  });
})();
