import React from "react";
import Hero from "../components/sections/Hero";
import ServiceMarquee from "../components/sections/ServiceMarquee";
import PlatformTabs from "../components/sections/PlatformTabs";
import Services from "../components/sections/Services";
import WorkflowPreview from "../components/sections/WorkflowPreview";
import Solutions from "../components/sections/Solutions";
import AEOGrader from "../components/sections/AEOGrader";
import CaseStudies from "../components/sections/CaseStudies";
import WhyUs from "../components/sections/WhyUs";
import Testimonials from "../components/sections/Testimonials";
import Insights from "../components/sections/Insights";
import Contact from "../components/sections/Contact";

const Home = () => {
  return (
    <main>
      <Hero />
      <ServiceMarquee />
      <PlatformTabs />
      <Services />
      <WorkflowPreview />
      <Solutions />
      <AEOGrader />
      <CaseStudies />
      <WhyUs />
      <Testimonials />
      <Insights />
      <Contact />
    </main>
  );
};

export default Home;
