const clamp01 = (v) => Math.max(0, Math.min(1, v));
const easeOutCubic = (u) => 1 - Math.pow(1 - clamp01(u), 3);
const springPop = (age) => (age <= 0 ? 0.001 : age > 0.7 ? 1 : 1 - Math.exp(-9.5 * age) * Math.cos(17 * age));

const TIMELINE = await fetch("./timeline.json").then((r) => r.json());
const TOTAL_DUR = Number(TIMELINE.duration);
const BEAT = 60 / Number(TIMELINE.bpm || 120);

const actEls = [1, 2, 3].map((n) => document.getElementById(`act${n}`));
const glow = document.getElementById("ambient-glow");
const subPill = document.getElementById("subtitle-pill");
const progressBar = document.getElementById("progress-bar");
const curtain = document.getElementById("fade-curtain");

function updateSubtitles(t) {
  let text = "";
  let alpha = 0;
  for (const clip of TIMELINE.voClips ?? []) {
    const start = clip.voStart - 0.08;
    const end = clip.voStart + clip.dur + 0.18;
    if (t >= start && t <= end) {
      text = clip.subtitle || "";
      alpha = Math.min(clamp01((t - start) / 0.16), clamp01((end - t) / 0.20));
      break;
    }
  }
  subPill.textContent = text;
  subPill.style.opacity = String(alpha);
  subPill.style.transform = `translateY(${(1 - alpha) * 10}px)`;
}

window.__renderTime = async function renderTime(t) {
  progressBar.style.width = `${clamp01(t / TOTAL_DUR) * 100}%`;
  updateSubtitles(t);

  const beatBump = Math.exp(-(((t % BEAT) / BEAT) * 8.0));
  const actNum = t < 4.0 ? 1 : t < 8.0 ? 2 : 3;
  actEls.forEach((el, i) => el.classList.toggle("active", i + 1 === actNum));

  if (actNum === 1) {
    glow.style.setProperty("--glow-a", "rgba(36,150,232,0.18)");
    glow.style.setProperty("--glow-b", "rgba(74,179,112,0.15)");
    const pop = springPop(t - 0.20);
    document.getElementById("card1").style.transform = `scale(${0.75 + pop * 0.25})`;
  } else if (actNum === 2) {
    glow.style.setProperty("--glow-a", "rgba(219,103,149,0.20)");
    glow.style.setProperty("--glow-b", "rgba(140,108,201,0.18)");
    const pop = springPop(t - 4.0);
    document.getElementById("card2").style.transform = `scale(${(0.85 + pop * 0.15) * (1 + beatBump * 0.025)})`;
  } else {
    glow.style.setProperty("--glow-a", "rgba(223,165,71,0.18)");
    glow.style.setProperty("--glow-b", "rgba(36,150,232,0.16)");
    const u = easeOutCubic((t - 8.0) / 0.45);
    document.getElementById("card3").style.transform = `translateY(${(1 - u) * 32}px) scale(${0.92 + u * 0.08})`;
  }

  curtain.style.opacity = t >= TOTAL_DUR - 0.55 ? String(clamp01((t - (TOTAL_DUR - 0.55)) / 0.52)) : "0";
};

window.__stageReady = true;
