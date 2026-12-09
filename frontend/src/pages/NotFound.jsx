import React, { useEffect } from "react";
import { Link } from "react-router-dom";

// Vercel serves index.html for every path, so unknown URLs return 200.
// Marking this view noindex tells Google (which renders JS) to drop them instead of
// indexing empty "soft 404" pages. Removed again when the visitor navigates away.
export default function NotFound() {
  useEffect(() => {
    const previousTitle = document.title;
    document.title = "Page not found | Growmatix";
    const robots = document.createElement("meta");
    robots.name = "robots";
    robots.content = "noindex";
    document.head.appendChild(robots);
    return () => {
      document.title = previousTitle;
      robots.remove();
    };
  }, []);

  return (
    <main className="min-h-[60vh] flex flex-col items-center justify-center text-center px-6 py-24">
      <h1 className="text-3xl md:text-4xl font-semibold mb-3">This page doesn't exist</h1>
      <p className="opacity-70 mb-8">It may have moved when we rebuilt growmatix.in.</p>
      <Link to="/" className="inline-block rounded-xl px-6 py-3 font-semibold bg-[#1554E8] text-white">
        Go to the homepage
      </Link>
    </main>
  );
}
