import React, { useState, useEffect } from "react";

const WORDS = ["AEO", "GEO", "OTT Ads", "Meta Ads", "Automation", "AI Workflows", "SEO"];

const RotatingText = () => {
  const [i, setI] = useState(0);

  useEffect(() => {
    const t = setInterval(() => setI((v) => (v + 1) % WORDS.length), 1900);
    return () => clearInterval(t);
  }, []);

  return (
    <span className="relative inline-flex h-[1.35em] min-w-[7ch] overflow-hidden align-bottom">
      <span
        key={i}
        className="gradient-text font-bold animate-in fade-in slide-in-from-bottom-4 duration-500"
      >
        {WORDS[i]}
      </span>
    </span>
  );
};

export default RotatingText;
