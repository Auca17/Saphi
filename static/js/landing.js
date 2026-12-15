/* Landing v5 (templates/waitlist/landing.html), next to public.js:
   1. The hero patio's wind pauses off screen.
   2. "Lo que no se ve": the panels are armed (roots hidden) and draw in
      once they scroll into view.
   3. The sandbox demo: four modes (aria-pressed buttons). While on screen
      it steps through them by itself; a tap picks one and stops that.
   Under reduced motion nothing moves: the panels stay drawn, the demo
   shows its still pictures and only changes when asked. */
(function () {
  if (!("IntersectionObserver" in window)) return;
  var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  document.querySelectorAll("[data-lv-wind]").forEach(function (el) {
    new IntersectionObserver(function (es) {
      el.classList.toggle("is-off", !es[0].isIntersecting);
    }).observe(el);
  });

  var under = document.querySelector("[data-lx-under]");
  if (under && !still) {
    under.classList.add("lx-armed");
    new IntersectionObserver(
      function (es, obs) {
        if (!es[0].isIntersecting) return;
        under.classList.add("is-in");
        obs.disconnect();
      },
      { threshold: 0.3 },
    ).observe(under);
  }

  var demo = document.querySelector("[data-lx-demo]");
  if (!demo) return;
  var buttons = [].slice.call(demo.querySelectorAll(".lx-mode"));
  var timer = null;
  var auto = !still;
  function show(mode) {
    demo.setAttribute("data-mode", mode);
    buttons.forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-mode") === mode));
    });
  }
  function next() {
    var i = buttons.findIndex(function (b) {
      return b.getAttribute("aria-pressed") === "true";
    });
    show(buttons[(i + 1) % buttons.length].getAttribute("data-mode"));
  }
  function stop() {
    clearInterval(timer);
    timer = null;
  }
  buttons.forEach(function (b) {
    b.addEventListener("click", function () {
      auto = false;
      stop();
      show(b.getAttribute("data-mode"));
    });
  });
  new IntersectionObserver(
    function (es) {
      if (es[0].isIntersecting && auto && !timer) timer = setInterval(next, 7000);
      else if (!es[0].isIntersecting) stop();
    },
    { threshold: 0.5 },
  ).observe(demo);
})();
