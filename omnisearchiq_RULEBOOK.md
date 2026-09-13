# OmniSearchIQ — Master Audit Rulebook (Authoritative, deterministic)

> Status: SPEC ONLY. Not yet implemented. Use to build Phase 3 (Rule Engine +
> Scoring) **after the Phase 2 crawler is validated**. All detection must be
> deterministic and derive from real crawl data (never fabricated).

## Rule record (every rule stores)
Rule ID · Rule Version · Rule Name · Category · Subcategory · Description ·
Detection Logic · Applicable Page Types · Eligibility · Severity · Weight ·
Scope · Evidence · Why It Matters · Recommended Fix · Verification Logic ·
Status · First Detected · Last Detected · Fixed Date · Occurrence Count

## Statuses
New · Open · In Progress · Fixed · Recurring · Ignored

## Severity base points
Critical 10 · High 7 · Medium 4 · Low 2 · Opportunity 1

## Score category default weights (admin-configurable)
Technical SEO 18% · On-Page 10% · Content 10% · AEO 10% · GEO 10% ·
AI Readiness 8% · Topical Authority 9% · Semantic SEO 6% · Entity Clarity 5% ·
Internal Linking 6% · Structured Data 4% · Trust & Expertise 4%

## Primary-topic detection weights
Title 25% · H1 20% · URL 15% · First meaningful content 10% · H2/H3 10% ·
Internal anchor text 8% · Breadcrumb 4% · Schema 3% · Meta description 2% ·
Body term importance 3%

## Page types
Homepage · Service · Product · Category · Location · Article · Guide ·
Comparison · FAQ · Contact · About · Author · Legal · Landing Page · Other

## Search intents
Informational · Commercial · Transactional · Navigational · Local

## False-positive controls
Ignore Issue · Ignore Rule for URL · Ignore Rule for Directory · Restore Ignored Issue

## No double penalty
Each occurrence stores a Primary Scoring Category + Secondary Display Categories.
One underlying defect must not be deducted twice.

## Recommendation format
What We Found · Why It Matters · Affected URL · Priority · Suggested Fix ·
Verification Condition · Example (where useful)

## Rule versioning
Substantial detection changes require a version increment. Historical audits
retain the rule version used at audit time (immutable history).

---

## Rules (ID | Name | Severity | Weight [| notes])

### Technical (TECH)
- TECH-001 Non-200 Internal Page | High 7
- TECH-002 Broken Internal Link | High 8
- TECH-003 Server Error | Critical 10
- TECH-004 Redirect Chain | Medium 4
- TECH-005 Redirect Loop | Critical 10
- TECH-006 Internal Link Points to Redirect | Medium 4
- TECH-007 HTTP Page on HTTPS Site | High 7
- TECH-008 Mixed Content | High 7
- TECH-009 Missing Canonical | Medium 4 (contextual)
- TECH-010 Multiple Canonicals | High 7
- TECH-011 Canonical Points to Error URL | Critical 9
- TECH-012 Canonical Points to Redirect | High 7
- TECH-013 Canonical Conflict | High 8
- TECH-014 Unexpected Non-Self Canonical | Medium 5
- TECH-015 Noindex Page in Sitemap | High 7
- TECH-016 Blocked Sitemap URL | High 7
- TECH-017 Broken Sitemap URL | High 7
- TECH-018 Redirected Sitemap URL | Medium 4
- TECH-019 Missing XML Sitemap | Medium 4
- TECH-020 Invalid Sitemap Entry | Medium 4
- TECH-021 Robots.txt Missing | Low 2
- TECH-022 Important Page Blocked by Robots | Critical 10
- TECH-023 Unexpected Noindex on Important Page | Critical 10
- TECH-024 Conflicting Robots Directives | High 7
- TECH-025 Excessive Crawl Depth | Medium 4
- TECH-026 Orphan Sitemap Page | High 6
- TECH-027 Excessive URL Parameters | Low 2
- TECH-028 Duplicate URL Variants | High 6
- TECH-029 Excessively Complex/Long URL | Low 2
- TECH-030 Non-Descriptive URL | Opportunity 1
- TECH-031 Missing HTML Language | Low 2
- TECH-032 Invalid Hreflang | High 7
- TECH-033 Missing Hreflang Return Link | Medium 5
- TECH-034 Hreflang Canonical Conflict | High 7
- TECH-035 Large HTML Document | Low 2

### On-Page (ONPAGE)
- ONPAGE-001 Missing Title | High 8
- ONPAGE-002 Duplicate Title | High 7
- ONPAGE-003 Very Short Title | Low 2
- ONPAGE-004 Excessively Long Title | Low 2
- ONPAGE-005 Generic Title | Medium 4
- ONPAGE-006 Title Does Not Match Primary Topic | Medium 5
- ONPAGE-007 Missing Meta Description | Low 2
- ONPAGE-008 Duplicate Meta Description | Medium 4
- ONPAGE-009 Generic Meta Description | Low 2
- ONPAGE-010 Missing H1 | High 7
- ONPAGE-011 Multiple Primary H1s With Conflicting Topics | Medium 4
- ONPAGE-012 Duplicate H1 Across Important Pages | Medium 5
- ONPAGE-013 Title and H1 Topic Mismatch | Medium 5
- ONPAGE-014 Weak Heading Hierarchy | Low 2
- ONPAGE-015 Skipped Heading Levels | Low 1
- ONPAGE-016 Primary Topic Missing From Main Content | High 6
- ONPAGE-017 Weak Introduction Topic Clarity | Medium 4
- ONPAGE-018 Page Intent Appears Unclear | Medium 4

### Content (CONTENT)
- CONTENT-001 Extremely Thin Content | High 7
- CONTENT-002 Low Content Depth | Medium 5
- CONTENT-003 Exact Duplicate Content | High 8
- CONTENT-004 Near Duplicate Content | High 6
- CONTENT-005 Template Dominates Unique Content | Medium 4
- CONTENT-006 Very Long Unstructured Paragraphs | Low 2
- CONTENT-007 Poor Scannability | Medium 3
- CONTENT-008 No Supporting Examples | Opportunity 1
- CONTENT-009 No Supporting Evidence on Fact-Heavy Page | Medium 4
- CONTENT-010 Potentially Stale Date-Sensitive Content | Medium 4
- CONTENT-011 Missing Update Information on Time-Sensitive Content | Low 2
- CONTENT-012 Repeated Content Blocks | Medium 3
- CONTENT-013 Weak Commercial Detail | Medium 4
- CONTENT-014 Weak Informational Completeness | Medium 4
- CONTENT-015 Missing Clear CTA on Commercial Page | Opportunity 2
- CONTENT-016 Content Does Not Match Page Intent | High 6

### Images (IMAGE)
- IMAGE-001 Broken Image | Medium 4
- IMAGE-002 Missing Alt Attribute | Low 2
- IMAGE-003 Suspicious Empty Alt on Informative Image | Low 2
- IMAGE-004 Non-Descriptive Filename | Opportunity 1
- IMAGE-005 Missing Width/Height | Low 1
- IMAGE-006 Lazy Loading Opportunity | Opportunity 1
- IMAGE-007 Large Image File | Medium 3
- IMAGE-008 Repeated Image Alt Text | Low 1

### Internal Links (LINK)
- LINK-001 Orphan Page | High 7
- LINK-002 Important Page Has Very Few Internal Links | High 6
- LINK-003 Excessive Internal Link Depth | Medium 4
- LINK-004 Broken Internal Link | High 7
- LINK-005 Internal Link to Redirect | Medium 3
- LINK-006 Generic Anchor Text Overuse | Medium 3
- LINK-007 Repeated Exact Anchor Overuse | Low 2
- LINK-008 Weak Contextual Linking | Medium 4
- LINK-009 Pillar Poorly Connected to Supporting Pages | High 5
- LINK-010 Supporting Pages Do Not Link Back to Pillar | Medium 4
- LINK-011 Important Page Weak Internal Authority | Medium 5
- LINK-012 Unbalanced Cluster Linking | Medium 4

### Structured Data (SCHEMA)
- SCHEMA-001 Invalid JSON-LD Syntax | High 7
- SCHEMA-002 Schema Type Does Not Match Page | High 6
- SCHEMA-003 Missing Organization Schema | Opportunity 2
- SCHEMA-004 Missing Breadcrumb Schema Where Breadcrumbs Exist | Opportunity 1
- SCHEMA-005 Article Missing Article Schema | Opportunity 2
- SCHEMA-006 Product Missing Product Schema | Medium 4
- SCHEMA-007 Local Business Page Missing LocalBusiness | Opportunity 2
- SCHEMA-008 Schema Missing Important Entity Name | Medium 3
- SCHEMA-009 Schema URL Mismatch | Medium 4
- SCHEMA-010 Conflicting Organization Entities | High 5
- SCHEMA-011 Conflicting Primary Schema Types | Medium 4
- SCHEMA-012 FAQ Schema Without Visible FAQ | High 6
- SCHEMA-013 Review Schema Without Visible Review Evidence | High 6
- SCHEMA-014 Missing Author in Article Schema | Low 2
- SCHEMA-015 Schema Entity Inconsistent With Visible Content | High 6

### Trust & Expertise (TRUST)
- TRUST-001 Missing About Page | Medium 4
- TRUST-002 Missing Contact Information | Medium 4
- TRUST-003 Missing Privacy Page | Medium 3
- TRUST-004 Missing Terms Page | Low 2
- TRUST-005 Article Has No Identifiable Author | Medium 4
- TRUST-006 Author Has No Supporting Bio | Opportunity 2
- TRUST-007 Fact-Heavy Content Lacks References | Medium 4
- TRUST-008 Company Identity Is Unclear | High 6
- TRUST-009 Contact Information Is Inconsistent | Medium 4
- TRUST-010 Unsupported Statistical Claims | Medium 4
- TRUST-011 Missing Publication/Updated Date on Time-Sensitive Editorial | Low 2
- TRUST-012 Missing Expert Attribution Where Expertise Is Central | Opportunity 2

### AEO
- AEO-001 Missing Direct Definition | Medium 5
- AEO-002 Question Heading Without Direct Answer | Medium 5
- AEO-003 Important Question Not Addressed | Medium 4
- AEO-004 Answer Buried Too Deep | Low 2
- AEO-005 Overly Vague Answer | Medium 4
- AEO-006 Answer Lacks Supporting Explanation | Low 2
- AEO-007 List Opportunity Not Structured | Opportunity 2
- AEO-008 Step-by-Step Opportunity | Opportunity 2
- AEO-009 Comparison Opportunity | Opportunity 2
- AEO-010 Table Opportunity | Opportunity 1
- AEO-011 Missing Summary on Long Informational Page | Opportunity 2
- AEO-012 Weak FAQ Coverage | Medium 4
- AEO-013 Heading Does Not Reflect Question Intent | Low 2
- AEO-014 Weak Answer Extraction Structure | Medium 4
- AEO-015 Definition Uses Undefined Jargon | Medium 3
- AEO-016 No Concise Explanation of Main Product/Service | High 6
- AEO-017 Question Coverage Concentrated on One Page | Opportunity 2
- AEO-018 Missing Decision-Stage Answers | Medium 4

### GEO
- GEO-001 Unclear Brand Identity | High 7
- GEO-002 Product/Service Entity Poorly Defined | High 6
- GEO-003 Inconsistent Entity Naming | Medium 5
- GEO-004 Weak Standalone Passage Clarity | Medium 5
- GEO-005 Unsupported Factual Claims | Medium 5
- GEO-006 Weak Source Attribution | Medium 4
- GEO-007 No Unique Information | Opportunity 2
- GEO-008 Weak Factual Specificity | Medium 4
- GEO-009 Entity Relationships Not Explained | Medium 4
- GEO-010 Key Claims Lack Context | Medium 4
- GEO-011 Weak Semantic Structure | Medium 4
- GEO-012 Important Topic Lacks Supporting Subtopics | High 5
- GEO-013 No Visible Authorship on Expert Content | Medium 4
- GEO-014 No Source Links on Research-Like Content | Medium 4
- GEO-015 Structured Data Does Not Reinforce Visible Entities | Medium 4
- GEO-016 Important Information Difficult to Extract | High 6
- GEO-017 Inconsistent Organization Details Across Site | High 5
- GEO-018 Weak Topic Context Around Important Entity | Medium 4
> GEO/AEO: never claim actual ChatGPT/Gemini/Perplexity visibility.

### AI Readiness (AIR)
- AIR-001 Core Business Purpose Unclear | High 7
- AIR-002 Primary Services Not Clearly Enumerated | Medium 5
- AIR-003 Primary Products Not Clearly Enumerated | Medium 5
- AIR-004 Entity References Inconsistent | Medium 5
- AIR-005 Important Content Poorly Structured | Medium 4
- AIR-006 Main Answer Requires Excessive Context | Medium 4
- AIR-007 Factual Claims Lack Evidence | Medium 4
- AIR-008 Organization Schema Missing/Weak | Opportunity 2
- AIR-009 Authorship Signals Weak | Medium 3
- AIR-010 Topic Relationships Poorly Connected | Medium 4
- AIR-011 Important Terminology Inconsistent | Medium 4
- AIR-012 Main Page Purpose Ambiguous | High 5

### Semantic SEO (SEM)
- SEM-001 Weak Primary Topic Confidence | Medium 4
- SEM-002 Primary Topic and Body Misalignment | High 6
- SEM-003 Weak Supporting Concept Coverage | Medium 4
- SEM-004 Important Related Concepts Missing | Opportunity 2
- SEM-005 Excessive Exact Phrase Repetition | Medium 4
- SEM-006 Extremely Narrow Vocabulary | Opportunity 2
- SEM-007 Heading Vocabulary Does Not Support Main Topic | Medium 4
- SEM-008 Cluster Pages Use Conflicting Terminology | Medium 4
- SEM-009 Semantic Overlap Between Two Pages | Medium 5
- SEM-010 Page Semantically Isolated From Site Cluster | Medium 5
- SEM-011 Important Entity Lacks Contextual Attributes | Opportunity 2
- SEM-012 Weak Topic-to-Intent Alignment | Medium 4

### Entity Clarity (ENTITY)
- ENTITY-001 Brand Name Inconsistent | High 6
- ENTITY-002 Organization Name Inconsistent With Schema | High 6
- ENTITY-003 Primary Service Naming Inconsistent | Medium 4
- ENTITY-004 Location Entity Inconsistent | Medium 4
- ENTITY-005 Person Entity Lacks Role Context | Opportunity 2
- ENTITY-006 Important Entity Introduced Without Explanation | Medium 3
- ENTITY-007 Related Entities Not Connected | Opportunity 2
- ENTITY-008 Schema Entity and Page Entity Conflict | High 6
- ENTITY-009 Primary Brand Entity Weakly Represented | Medium 5
- ENTITY-010 Service Entity Lacks Supporting Attributes | Opportunity 2

### Topical Authority (TOPIC)
- TOPIC-001 Core Topic Insufficient Supporting Content | High 6
- TOPIC-002 Topic Cluster Missing Pillar | Medium 5
- TOPIC-003 Pillar Missing Supporting Content | Medium 5
- TOPIC-004 Supporting Content Poorly Interlinked | Medium 4
- TOPIC-005 Important Subtopic Missing | Opportunity 3
- TOPIC-006 Question Coverage Weak Across Cluster | Medium 4
- TOPIC-007 Commercial Topic Has No Informational Support | Medium 4
- TOPIC-008 Informational Cluster Has No Commercial Path | Opportunity 2
- TOPIC-009 Topic Coverage Shallow | Medium 5
- TOPIC-010 Topic Coverage Fragmented | Medium 4
- TOPIC-011 Multiple Weak Pages Same Subtopic | Medium 5
- TOPIC-012 Important Topic No Clear Internal Authority Hub | Medium 5
- TOPIC-013 Search Journey Stage Missing | Opportunity 3
- TOPIC-014 Location/Service Cluster Incomplete | Opportunity 3
- TOPIC-015 Topic Ownership Below Expected Coverage | Opportunity 2
