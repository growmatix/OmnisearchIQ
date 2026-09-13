// Centralized mock data for Growmatix AI-enabled revamp.
// NOTE: All content here is MOCK data. It will be replaced with backend data later.

export const NAV_LINKS = [
  { label: "Home", to: "/" },
  { label: "AI Workflows", to: "/ai-workflows" },
  { label: "Services", to: "/#services" },
  { label: "Solutions", to: "/#solutions" },
  { label: "OmniSearchIQ", to: "/omnisearchiq", badge: "NEW" },
  { label: "Case Studies", to: "/#case-studies" },
  { label: "Insights", to: "/#insights" },
  { label: "Contact", to: "/#contact" },
];

export const STATS = [
  { value: "120+", label: "Happy Clients" },
  { value: "10+", label: "Years Experience" },
  { value: "4.8x", label: "Avg. ROAS Lift" },
  { value: "3.2M+", label: "Leads Generated" },
];

export const HERO = {
  eyebrow: "AI-Powered Growth Operating System",
  title: "Your Trusted AI Marketing Squad",
  highlight: "AI Marketing",
  subtitle:
    "Growmatix blends research-driven B2B strategy with autonomous AI workflows — capturing, nurturing and closing leads on autopilot across search, social, OTT and beyond.",
  primaryCta: "Book a Free AI Audit",
  secondaryCta: "Explore AI Workflows",
  image:
    "https://images.unsplash.com/photo-1674027444485-cec3da58eef4?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200",
};

// GoHighLevel-style all-in-one platform tabs
export const PLATFORM_TABS = [
  {
    id: "capture",
    label: "Capture",
    title: "Get more leads in the door",
    desc: "Attract the right people, turn interest into leads and keep your pipeline full — powered by AI.",
    features: [
      "AI CRM & Smart Pipelines",
      "Voice AI & Conversation AI",
      "Websites, Funnels & Landing Pages",
      "Forms, Surveys & Quizzes",
      "Social Planner & Chat Widget",
      "Ad Manager (Google / Meta / OTT)",
    ],
  },
  {
    id: "nurture",
    label: "Nurture",
    title: "Build relationships that convert",
    desc: "The tools you need to follow up, stay relevant and build trust — automatically.",
    features: [
      "Unified Inbox (SMS, WhatsApp, DM, Email)",
      "Workflows & Automations",
      "AI Appointment Booking",
      "Smart Reminders & Follow-ups",
      "Ringless Voicemail Drops",
      "Multi-channel Drip Campaigns",
    ],
  },
  {
    id: "close",
    label: "Close",
    title: "Close deals with less back-and-forth",
    desc: "Remove friction and turn conversations into paying customers.",
    features: [
      "AI Lead Scoring",
      "Estimates, Proposals & Invoicing",
      "Payment Integrations & Text-2-Pay",
      "Paid Calendars & Order Forms",
      "One-click Upsell Funnels",
      "Memberships & Courses",
    ],
  },
  {
    id: "evangelize",
    label: "Evangelize",
    title: "Create fans, not just customers",
    desc: "Turn happy customers into reviews, referrals and buzz.",
    features: [
      "Reputation Management",
      "AI Review Replies",
      "Automated Review Requests",
      "Referral & Affiliate Manager",
      "Video Review Capture",
      "Communities & Loyalty",
    ],
  },
  {
    id: "reactivate",
    label: "Reactivate",
    title: "Get back on their radar",
    desc: "Re-engage past leads and customers with timely, AI-timed messages that drive repeat sales.",
    features: [
      "Broadcast Campaigns (Email/SMS/WA)",
      "Smart Lists & Segmentation",
      "Database Reactivation AI",
      "Birthday & Seasonal Automations",
      "Newsletter Automation",
      "Content AI",
    ],
  },
];

export const SERVICES = [
  {
    icon: "Search",
    title: "SEO & AEO/GEO",
    desc: "Rank on Google and get cited by AI answer engines like ChatGPT, Perplexity & Gemini.",
    tag: "Organic",
  },
  {
    icon: "Share2",
    title: "Social Media Marketing",
    desc: "Turn your social presence into a conversion machine with AI-scheduled content.",
    tag: "Social",
  },
  {
    icon: "Clapperboard",
    title: "Video & Creative",
    desc: "Compelling visual stories and ad creatives that resonate and convert.",
    tag: "Creative",
  },
  {
    icon: "MousePointerClick",
    title: "Performance / PPC",
    desc: "Immediate results and maximum ROI with expertly managed paid campaigns.",
    tag: "Paid",
  },
  {
    icon: "PenLine",
    title: "Content Development",
    desc: "SEO-friendly, AI-assisted content tailored to your audience's intent.",
    tag: "Content",
  },
  {
    icon: "Workflow",
    title: "AI Automation",
    desc: "CRM automation, lead management and email journeys that run themselves.",
    tag: "Automation",
  },
];

// Featured solutions: AEO/GEO, OTT Ads, Meta Ads
export const SOLUTIONS = [
  {
    id: "aeo-geo",
    badge: "AEO / GEO",
    title: "Answer & Generative Engine Optimization",
    desc: "The future of search is answers, not links. We optimize your brand to be the cited, recommended answer inside ChatGPT, Perplexity, Gemini and Google AI Overviews.",
    points: [
      "Entity & knowledge-graph optimization",
      "LLM citation & brand-mention tracking",
      "Structured data & schema for AI crawlers",
      "Prompt-intent content architecture",
    ],
    image:
      "https://images.unsplash.com/photo-1551288049-bebda4e38f71?crop=entropy&cs=srgb&fm=jpg&q=85&w=1000",
    stat: "68% of searches now end without a click",
  },
  {
    id: "ott",
    badge: "OTT / CTV ADS",
    title: "OTT & Connected-TV Advertising",
    desc: "Reach premium audiences on the big screen. We plan, launch and optimize non-skippable ads across streaming platforms with full-funnel attribution.",
    points: [
      "Programmatic CTV buying",
      "Household & audience targeting",
      "Creative built for the living room",
      "Cross-device conversion tracking",
    ],
    image:
      "https://images.unsplash.com/photo-1560169897-fc0cdbdfa4d5?crop=entropy&cs=srgb&fm=jpg&q=85&w=1000",
    stat: "2.3x higher completion vs. digital video",
  },
  {
    id: "meta",
    badge: "META ADS",
    title: "Meta (Facebook & Instagram) Advertising",
    desc: "Scale profitably on Meta with AI-driven creative testing, advantage+ campaigns and razor-sharp audience signals feeding your CRM.",
    points: [
      "Advantage+ & AI creative testing",
      "Full-funnel retargeting flows",
      "Server-side CAPI tracking",
      "Creative studio for scroll-stoppers",
    ],
    image:
      "https://images.unsplash.com/photo-1611926653458-09294b3142bf?crop=entropy&cs=srgb&fm=jpg&q=85&w=1000",
    stat: "4.8x average return on ad spend",
  },
];

// AI Workflow builder demo steps
export const WORKFLOW_NODES = [
  { id: 1, icon: "Zap", title: "Trigger", sub: "New lead from Meta Ad", color: "#34E3A6" },
  { id: 2, icon: "Bot", title: "AI Qualify", sub: "Conversation AI scores intent", color: "#22D3EE" },
  { id: 3, icon: "MessageSquare", title: "Multi-channel", sub: "SMS + WhatsApp + Email", color: "#8B7DFF" },
  { id: 4, icon: "CalendarCheck", title: "Auto-Book", sub: "Meeting on your calendar", color: "#34E3A6" },
  { id: 5, icon: "TrendingUp", title: "Close & Report", sub: "Pipeline + revenue synced", color: "#22D3EE" },
];

export const WORKFLOW_TEMPLATES = [
  { icon: "PhoneCall", name: "Speed-to-Lead", desc: "Contact new leads in under 60s via AI voice + SMS.", runs: "12.4k runs" },
  { icon: "Star", name: "Review Booster", desc: "Auto-request reviews and reply with AI.", runs: "8.1k runs" },
  { icon: "RefreshCw", name: "Database Reactivation", desc: "Wake up cold leads with AI-timed offers.", runs: "5.7k runs" },
  { icon: "CalendarClock", name: "No-Show Rescue", desc: "Reduce no-shows with smart reminders.", runs: "9.9k runs" },
  { icon: "Filter", name: "Lead Nurture Funnel", desc: "Multi-touch journey until sales-ready.", runs: "15.2k runs" },
  { icon: "ShoppingCart", name: "Abandoned Cart", desc: "Recover lost carts across channels.", runs: "6.3k runs" },
];

export const WHY_US = [
  { icon: "Target", title: "Tailored Strategies", desc: "Every plan is engineered around your ICP and revenue goals." },
  { icon: "BarChart3", title: "Data-Driven", desc: "Decisions backed by analytics, not guesswork." },
  { icon: "Sparkles", title: "AI-First", desc: "Deep AI woven across the full customer lifecycle." },
  { icon: "Palette", title: "Creative Excellence", desc: "Scroll-stopping creative that actually converts." },
  { icon: "Users", title: "Expert Team", desc: "A senior squad that treats your growth as our own." },
  { icon: "Globe2", title: "Glocal Reach", desc: "Global reach with sharp local expertise." },
];

export const CLIENTS = [
  { name: "Proclin Research", logo: "https://growmatix.in/wp-content/uploads/2024/05/Proclin.svg" },
  { name: "Nukleus", logo: "https://growmatix.in/wp-content/uploads/2024/05/Nukleus.svg" },
  { name: "Swatra", logo: "https://growmatix.in/wp-content/uploads/2024/05/Swatra.svg" },
  { name: "Lingayas Vidyapeeth", logo: "https://growmatix.in/wp-content/uploads/2024/05/Lingayas.svg" },
  { name: "Litera Center", logo: "https://growmatix.in/wp-content/uploads/2024/05/Litera.svg" },
  { name: "Orbis Upskill", logo: "https://growmatix.in/wp-content/uploads/2024/05/Orbis.svg" },
];

// Scrolling service strip under the hero
export const SERVICE_MARQUEE = [
  { icon: "Search", label: "AEO" },
  { icon: "Bot", label: "GEO" },
  { icon: "Tv", label: "OTT Ads" },
  { icon: "Facebook", label: "Meta Ads" },
  { icon: "Workflow", label: "Automation" },
  { icon: "TrendingUp", label: "SEO" },
  { icon: "MousePointerClick", label: "PPC" },
  { icon: "PenLine", label: "Content" },
  { icon: "Clapperboard", label: "Video" },
  { icon: "Share2", label: "Social" },
];

export const TESTIMONIALS = [
  {
    quote:
      "The entire thought process and delivery is seamless. Their AI workflows book meetings while we sleep. Highly recommended.",
    name: "Mukul Maurya",
    role: "CEO, Proclin Research Pvt Ltd",
    avatar:
      "https://images.unsplash.com/photo-1560250097-0b93528c311a?crop=entropy&cs=srgb&fm=jpg&q=85&w=200",
  },
  {
    quote:
      "End-to-end solution customised to our priorities. This team understands market dynamics — we happily outsource all our marketing to them.",
    name: "Nipun Gupta",
    role: "Founder, Nukleus",
    avatar:
      "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?crop=entropy&cs=srgb&fm=jpg&q=85&w=200",
  },
  {
    quote:
      "Our AEO strategy got us cited inside ChatGPT answers for our category. Inbound demo requests are up 3x this quarter.",
    name: "Aarohi Sharma",
    role: "VP Marketing, Vertex Labs",
    avatar:
      "https://images.unsplash.com/photo-1627161683077-e34782c24d81?crop=entropy&cs=srgb&fm=jpg&q=85&w=200",
  },
  {
    quote:
      "The OTT and Meta ad combo delivered a 4.8x ROAS. Attribution is finally clear and the reporting dashboards are beautiful.",
    name: "Daniel Okoro",
    role: "Growth Lead, Nimbus SaaS",
    avatar:
      "https://images.pexels.com/photos/37148308/pexels-photo-37148308.jpeg?auto=compress&cs=tinysrgb&h=200&w=200",
  },
];

export const INSIGHTS = [
  {
    date: "27 Mar 2026",
    tag: "AEO / GEO",
    title: "Measuring B2B SEO ROI: Metrics That Actually Matter",
    excerpt:
      "Organic pipeline value, lead attribution, content performance, and KPIs that prove organic works.",
    image:
      "https://images.unsplash.com/photo-1460925895917-afdab827c52f?crop=entropy&cs=srgb&fm=jpg&q=85&w=800",
  },
  {
    date: "27 Mar 2026",
    tag: "Automation",
    title: "Brand Mentions & Unlinked Citations: The Hidden SEO Signal",
    excerpt:
      "How unlinked brand mentions act as hidden signals — and how AI helps you monitor and convert them.",
    image:
      "https://images.unsplash.com/photo-1551288049-bebda4e38f71?crop=entropy&cs=srgb&fm=jpg&q=85&w=800",
  },
  {
    date: "26 Mar 2026",
    tag: "Strategy",
    title: "Internal Linking Strategy for B2B Websites",
    excerpt:
      "Build an internal linking structure that distributes link equity and reduces crawl depth.",
    image:
      "https://images.unsplash.com/photo-1666875753105-c63a6f3bdc86?crop=entropy&cs=srgb&fm=jpg&q=85&w=800",
  },
];

export const CONTACT = {
  phone1: "+91 - 8448439198",
  phone2: "+91 - 9205094648",
  email: "info@growmatix.in",
  address: "55, 2nd Floor, MyTimeCo.Work, SAKET, NEW DELHI, 110030",
  whatsapp: "https://api.whatsapp.com/send?phone=918448439198",
};

// Case studies / client success stories
export const CASE_STUDIES = [
  {
    id: "nukleus",
    client: "Nukleus",
    industry: "Coworking & Managed Offices",
    tagline: "From Startup to Listed Company",
    website: "nukleus.work",
    tags: ["SEO", "Social Media", "Branding", "Automation"],
    image: "https://images.pexels.com/photos/14527417/pexels-photo-14527417.jpeg?auto=compress&cs=tinysrgb&w=900",
    headline: "From a single-city startup to a publicly listed workspace brand",
    challenge:
      "Launched in 2019, Nukleus needed to build national brand authority fast, fill 14+ centres across Delhi, Noida, Gurgaon and Bengaluru, and project the credibility of a market leader on its journey to a public listing.",
    approach:
      "We owned their end-to-end marketing, branding and outreach — location-led SEO, always-on social, high-intent lead-gen campaigns, and CRM automation that routed every enquiry to the right centre in seconds.",
    metrics: [
      { value: "Startup→IPO", label: "Growth journey" },
      { value: "14+", label: "Centres, 4 cities" },
      { value: "+410%", label: "Inbound enquiries" },
    ],
  },
  {
    id: "proclin",
    client: "Proclin Research",
    industry: "Clinical Research (CRO)",
    tagline: "From Domestic to Global",
    website: "proclinresearch.com",
    tags: ["SEO", "Video", "Content", "AEO / GEO"],
    image: "https://images.pexels.com/photos/15238817/pexels-photo-15238817.jpeg?auto=compress&cs=tinysrgb&w=900",
    headline: "Taking a trusted CRO from domestic reputation to global reach",
    challenge:
      "Proclin delivers clinical operations, site partnerships and monitoring services — but a limited digital footprint held back credibility with international pharma and medical-device sponsors.",
    approach:
      "We built authority through thought-leadership content and video, engineered SEO for global research keywords, and optimized for AI answer engines so sponsors worldwide discover and cite Proclin.",
    metrics: [
      { value: "Domestic→Global", label: "Market expansion" },
      { value: "+540%", label: "Organic traffic" },
      { value: "12+", label: "Countries reached" },
    ],
  },
  {
    id: "orbis",
    client: "Orbis Upskill",
    industry: "EdTech",
    tagline: "Scaling enrolments profitably",
    website: "",
    tags: ["Meta Ads", "PPC", "AI Workflows"],
    image: "https://images.pexels.com/photos/12903168/pexels-photo-12903168.jpeg?auto=compress&cs=tinysrgb&w=900",
    headline: "Cut cost-per-enrolment by 46% at scale",
    challenge:
      "Rising ad costs and manual follow-up capped enrolments despite strong course demand.",
    approach:
      "Advantage+ Meta campaigns feeding an AI speed-to-lead workflow that booked counselling calls in under 60 seconds.",
    metrics: [
      { value: "-46%", label: "Cost per enrolment" },
      { value: "6.2x", label: "Return on ad spend" },
      { value: "<60s", label: "Avg. lead response" },
    ],
  },
  {
    id: "vertex",
    client: "Vertex Labs",
    industry: "B2B SaaS",
    tagline: "Winning the AI-answer era",
    website: "",
    tags: ["AEO / GEO", "SEO", "AI Workflows"],
    image: "https://images.unsplash.com/photo-1517048676732-d65bc937f952?crop=entropy&cs=srgb&fm=jpg&q=85&w=900",
    headline: "3x inbound demos with an AEO-first content engine",
    challenge:
      "Vertex ranked well on Google but was invisible inside AI answer engines, losing high-intent buyers who never clicked.",
    approach:
      "We rebuilt their entity graph, shipped schema across 40+ pages, and launched an AI content workflow targeting prompt-intent queries.",
    metrics: [
      { value: "+312%", label: "Inbound demos" },
      { value: "18", label: "AI-answer citations" },
      { value: "4.1x", label: "Organic pipeline" },
    ],
  },
];

// Canned responses for the mock AI assistant widget
export const AI_CANNED = [
  "Great question! Growmatix builds AI workflows that capture, nurture and close leads automatically. Want me to book you a free AI audit?",
  "We specialize in AEO/GEO (getting cited by ChatGPT & Perplexity), OTT/CTV ads, and Meta advertising — all wired into one AI-powered CRM.",
  "Our clients see an average 4.8x ROAS and 3x more inbound demos. I can share a tailored plan — what's your industry?",
  "You can reach the team at info@growmatix.in or +91-8448439198. Shall I connect you now?",
];
