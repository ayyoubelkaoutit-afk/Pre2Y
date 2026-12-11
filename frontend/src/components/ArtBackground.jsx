import { useEffect } from 'react';

// Seamless Background Diffusion & Monochromatic Film Grain (No Hard Edges / No Clipped Dome)
export default function ArtBackground() {
  useEffect(() => {
    const canvas = document.getElementById('art');
    const ctx = canvas?.getContext('2d', { willReadFrequently: true });
    if (!ctx) return;

    const draw = () => {
      const w = window.innerWidth;
      const h = window.innerHeight;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);

      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      canvas.style.width = `${w}px`;
      canvas.style.height = `${h}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      // Matte cool grey base
      ctx.fillStyle = '#D5D5D5';
      ctx.fillRect(0, 0, w, h);

      // Unclipped, ultra-soft overlapping radial color glows with heavy blur
      ctx.save();
      const blurRadius = Math.round(w * 0.065);
      ctx.filter = `blur(${blurRadius}px)`;

      const glows = [
        // [cx, cy, r_ratio, [c0, c1, c2]]
        [
          0.26, 
          0.42, 
          0.36, 
          ['rgba(10, 36, 114, 0.78)', 'rgba(24, 82, 205, 0.35)', 'rgba(213, 213, 213, 0)']
        ],
        [
          0.48, 
          0.34, 
          0.34, 
          ['rgba(56, 132, 245, 0.55)', 'rgba(135, 195, 255, 0.25)', 'rgba(213, 213, 213, 0)']
        ],
        [
          0.68, 
          0.46, 
          0.35, 
          ['rgba(255, 255, 255, 0.92)', 'rgba(248, 250, 255, 0.45)', 'rgba(213, 213, 213, 0)']
        ],
        [
          0.74, 
          0.92, 
          0.34, 
          ['rgba(10, 36, 114, 0.72)', 'rgba(32, 98, 224, 0.30)', 'rgba(213, 213, 213, 0)']
        ]
      ];

      glows.forEach(([gx, gy, gr, colors]) => {
        const rad = gr * w;
        const g = ctx.createRadialGradient(gx * w, gy * h, 0, gx * w, gy * h, rad);
        g.addColorStop(0, colors[0]);
        g.addColorStop(0.5, colors[1]);
        g.addColorStop(1, colors[2]);
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, w, h);
      });
      ctx.restore();

      // Deterministic Mulberry32 (seed = 4099) triangular-Gaussian film grain (grainStrength = 16)
      ctx.filter = 'none';
      const image = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const data = image.data;
      let seed = 4099;
      const rand = () => {
        seed |= 0;
        seed = (seed + 0x6d2b79f5) | 0;
        let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
        t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
      };

      const grainStrength = 16;
      for (let i = 0; i < data.length; i += 4) {
        // Triangular noise: (rand() + rand() - 1.0) * grainStrength
        const n = (rand() + rand() - 1.0) * grainStrength;
        data[i] = Math.max(0, Math.min(255, data[i] + n));
        data[i + 1] = Math.max(0, Math.min(255, data[i + 1] + n));
        data[i + 2] = Math.max(0, Math.min(255, data[i + 2] + n));
      }
      ctx.putImageData(image, 0, 0);
    };

    let frame;
    const resize = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(draw);
    };

    resize();
    window.addEventListener('resize', resize);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('resize', resize);
    };
  }, []);

  return (
    <canvas
      id="art"
      aria-hidden="true"
      style={{
        position: 'fixed',
        inset: 0,
        width: '100vw',
        height: '100vh',
        zIndex: 0,
        pointerEvents: 'none'
      }}
    />
  );
}
