import React, { useEffect, useRef } from "react";

/**
 * Self-contained animated AI neural-network visual (canvas).
 * No external assets — smooth infinite loop, theme-matched glow.
 */
const HeroVisual = () => {
  const canvasRef = useRef(null);
  const rafRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let width = 0;
    let height = 0;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);

    const COLORS = ["#34E3A6", "#22D3EE", "#8B7DFF"];
    let nodes = [];

    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      width = rect.width;
      height = rect.height;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = width * dpr;
      canvas.height = height * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      buildNodes();
    };

    const buildNodes = () => {
      const count = Math.max(26, Math.floor((width * height) / 14000));
      nodes = Array.from({ length: count }, () => ({
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * 0.25,
        vy: (Math.random() - 0.5) * 0.25,
        r: Math.random() * 2 + 1.2,
        c: COLORS[Math.floor(Math.random() * COLORS.length)],
        pulse: Math.random() * Math.PI * 2,
      }));
    };

    let t = 0;
    const linkDist = 120;

    const draw = () => {
      t += 0.016;
      ctx.clearRect(0, 0, width, height);

      const cx = width / 2;
      const cy = height / 2;

      // central AI core glow
      const coreR = 26 + Math.sin(t * 1.6) * 5;
      const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, coreR * 3.5);
      grad.addColorStop(0, "rgba(52,227,166,0.35)");
      grad.addColorStop(0.5, "rgba(34,211,238,0.10)");
      grad.addColorStop(1, "rgba(6,10,22,0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cx, cy, coreR * 3.5, 0, Math.PI * 2);
      ctx.fill();

      // move + draw connections
      for (let i = 0; i < nodes.length; i++) {
        const n = nodes[i];
        n.x += n.vx;
        n.y += n.vy;
        if (n.x < 0 || n.x > width) n.vx *= -1;
        if (n.y < 0 || n.y > height) n.vy *= -1;

        for (let j = i + 1; j < nodes.length; j++) {
          const m = nodes[j];
          const dx = n.x - m.x;
          const dy = n.y - m.y;
          const d = Math.hypot(dx, dy);
          if (d < linkDist) {
            const a = (1 - d / linkDist) * 0.5;
            ctx.strokeStyle = `rgba(52,227,166,${a})`;
            ctx.lineWidth = 0.7;
            ctx.beginPath();
            ctx.moveTo(n.x, n.y);
            ctx.lineTo(m.x, m.y);
            ctx.stroke();
          }
        }
      }

      // draw nodes with soft glow
      for (const n of nodes) {
        n.pulse += 0.04;
        const glow = 0.6 + Math.sin(n.pulse) * 0.4;
        ctx.shadowBlur = 12;
        ctx.shadowColor = n.c;
        ctx.fillStyle = n.c;
        ctx.globalAlpha = glow;
        ctx.beginPath();
        ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
      ctx.shadowBlur = 0;

      // core node
      ctx.fillStyle = "#EAFFF7";
      ctx.shadowBlur = 24;
      ctx.shadowColor = "#34E3A6";
      ctx.beginPath();
      ctx.arc(cx, cy, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.shadowBlur = 0;

      rafRef.current = requestAnimationFrame(draw);
    };

    resize();
    draw();
    const ro = new ResizeObserver(resize);
    ro.observe(canvas);

    return () => {
      cancelAnimationFrame(rafRef.current);
      ro.disconnect();
    };
  }, []);

  return (
    <div className="relative w-full h-[360px] md:h-[440px] rounded-2xl overflow-hidden bg-gradient-to-br from-[#0A1428] via-[#0B1120] to-[#0E1B2E]">
      {/* animated grid sheen */}
      <div className="absolute inset-0 opacity-40 grid-bg" />
      <canvas ref={canvasRef} className="absolute inset-0 w-full h-full" />
      {/* scanning line */}
      <div className="absolute inset-x-0 h-24 bg-gradient-to-b from-transparent via-[#34E3A6]/10 to-transparent animate-scan pointer-events-none" />
      {/* label */}
      <div className="absolute top-4 left-4 flex items-center gap-2 text-xs text-slate-300 glass rounded-full px-3 py-1.5">
        <span className="h-2 w-2 rounded-full bg-[#34E3A6] animate-pulse" />
        Neural growth engine · live
      </div>
    </div>
  );
};

export default HeroVisual;
