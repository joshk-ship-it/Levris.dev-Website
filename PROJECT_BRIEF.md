# Project Brief: Levris.dev Agency Website

## 1. Goal

- **Problem:** Levris.dev needs a professional website that establishes credibility when potential clients research the agency after receiving outreach or being introduced to the business.
- **Who experiences it:** Business owners and decision-makers interested in automation services.
- **Desired outcome:** A polished, professional website that communicates what Levris does, establishes legitimacy, and directs visitors toward booking a discovery call.
- **Why this is useful:** The website serves as a digital business card. Its primary purpose is to give potential clients confidence in the agency, demonstrate its services, and provide a straightforward way to schedule a sales conversation.
- **Current process (if any):** Building the website from scratch using Claude Code.

## 2. Finished Product

- **Type:** Professional agency website.
- **Intended user:** Potential business clients researching Levris.dev.
- **Where it will run:** Publicly accessible website using a custom domain.
- **Main things the user can do:**
  - Understand what Levris does.
  - Review the agency's services and capabilities.
  - See relevant credibility indicators and social proof.
  - Book a discovery call through Calendly.
- **Expected outputs:** A complete, responsive, publicly accessible website.
- **Deliverable destination:** Website source code in the project directory, deployed through Vercel.
- **How it will be used:** Primarily as a credibility-building website linked in cold outreach, proposals, and other business communications. Visitors should be encouraged to schedule a discovery call.

## 3. Features and Priorities

- **Must have:**
  - Professional hero section immediately communicating what Levris does and the value it provides.
  - Social proof or credibility section directly below the hero.
  - Clear presentation of agency services.
  - Consistent CTA buttons throughout the website directing visitors to the same Calendly booking link.
  - Professional discovery-call booking experience.
  - Responsive desktop and mobile layouts.
  - Custom domain support for Levris.dev.
  - Functional navigation and all website links.
  - Professional, cohesive visual identity.

- **Should have:**
  - About section introducing the agency.
  - Short explanation of how Levris works with clients.
  - Simple footer containing relevant business information and links.
  - Subtle animations and interactions where they improve the experience.

- **Optional:**
  - Additional sections if they meaningfully improve credibility or explain the services.
  - Subtle visual details that make the website feel polished and distinctive.

- **Avoid:**
  - Contact forms.
  - Chat widgets.
  - Complicated interactive applications.
  - Demo-request systems.
  - Unnecessary pages and features.
  - Excessive text and generic agency marketing language.
  - Overly complicated animations.
  - Features that distract visitors from booking a call.
  - Fake testimonials, invented client results, or misleading claims.

The website should remain simple. Do not add features just because they are common on agency websites.

## 4. Examples and References

- **Screenshots, files, URLs, docs:**
  - https://leftclick.ai/ — Reference for the overall agency website concept and structure.
  - https://www.loom.com/share/378acaac30ab420a83079069c8d66eca — Website creation walkthrough and inspiration.

- **Existing project files or implementations:** Review the existing project directory before creating or modifying anything.

- **Example inputs:** Potential client visits the website after receiving a cold email or reviewing a proposal.

- **Expected outputs:** The visitor understands what Levris offers, gains confidence in the agency, and can immediately book a discovery call.

- **What I like about these references:**
  - Simple agency positioning.
  - Strong hero section.
  - Social proof immediately following the hero.
  - Professional appearance.
  - Clear messaging.
  - Straightforward booking process.
  - No unnecessary steps between visiting the website and scheduling a call.

- **What not to copy:**
  - Do not blindly reproduce another agency's branding, copy, layout, or identity.
  - Use references for direction, not duplication.
  - Create an original identity for Levris.dev.

If references conflict with my requirements, flag the conflict.

## 5. AI Instructions and Examples

Not applicable. The website does not require an AI model to repeatedly classify, extract, transform, or generate information.

## 6. Design and Workflow

### Websites and apps

- **Layout and navigation:**

  Follow this general priority:

  1. Hero header:
     - Immediately communicate what Levris does.
     - Explain the business value and problems it solves.
     - Include a prominent discovery-call CTA.

  2. Social proof:
     - Position immediately below the hero.
     - Establish credibility using legitimate experience, relevant technologies, capabilities, and verifiable results.
     - If actual client testimonials or case studies are unavailable, use honest alternatives such as tools and platforms the agency works with.
     - Never invent client relationships, logos, testimonials, or financial results.

  3. Services:
     - Clearly explain the main services Levris provides.
     - Keep descriptions concise and focused on business outcomes.

  4. Additional content:
     - Include an About section or process section if useful.
     - Avoid unnecessary filler.

  5. Final CTA:
     - Encourage visitors to book a discovery call.

  6. Footer:
     - Keep it minimal and professional.

- **Visual style:**
  - Modern, minimal, professional, and polished.
  - Should communicate a serious automation agency rather than a generic AI startup.
  - Strong typography and clear visual hierarchy.
  - Consistent spacing, colors, and design elements.
  - Avoid generic templates and excessive gradients or animations.
  - Create a distinctive visual identity for Levris.
  - Ask me for design preferences and references before finalizing the direction.

- **Main interactions:**
  - Navigation links should work correctly.
  - All primary CTA buttons must direct to the same Calendly discovery-call booking URL.
  - The booking experience should be straightforward.
  - No contact forms or unnecessary intermediate steps.

- **Mobile requirements:**
  - Fully responsive.
  - Properly formatted typography, spacing, navigation, and CTA buttons.
  - Booking link must work correctly on mobile.
  - No horizontal overflow or broken layouts.

- **Loading, empty, success, and error states:**
  - Ensure all website elements load correctly.
  - No broken images, missing assets, or dead links.
  - Provide appropriate feedback for any interactive elements.
  - Ensure external booking links work.

### Booking and hosting workflow

**Calendly setup:**

I need help setting up a free Calendly account and configuring a professional discovery-call booking page.

- Platform: Calendly.
- Event name: Levris — Discovery Call.
- Duration: 30 minutes.
- Purpose: Understand the prospect's business, identify operational bottlenecks, and explore potential automation opportunities.
- Connect my calendar to prevent scheduling conflicts.
- Help determine appropriate booking questions.
- Use the same booking URL for every CTA throughout the website.
- Ask me to provide the final booking URL once the account and event are configured.
- Do not invent or assume the booking URL.

**Hosting and deployment:**

- Preferred hosting platform: Vercel.
- Use the free hosting plan if it supports the project requirements.
- The website should be publicly accessible.
- Help me deploy the finished website.
- Help configure my existing custom domain, Levris.dev.
- Explain any required DNS changes before making them.
- Verify that the website works through the custom domain after deployment.
- Do not assume paid services are necessary.

## 7. Constraints and Preferences

### Hard constraints

- **Required tools, platforms, integrations:**
  - Claude Code for development.
  - Vercel for hosting and deployment.
  - Calendly for discovery-call scheduling.
  - Levris.dev as the custom domain.

- **Budget limits:** Prefer free tools and services wherever practical. Do not introduce paid subscriptions without explaining why they are necessary and obtaining approval.

- **Cost per run, and the amount that needs approval:** Not applicable.

- **Secrets needed:**
  - Calendly booking URL.
  - Any required deployment credentials or environment variables.
  - Never hardcode secret values into source code.
  - Store secrets securely and document required variable names in .env.example where applicable.

- **Privacy and data-handling rules:**
  - Do not expose credentials, API keys, or private information.
  - Do not collect unnecessary visitor information.
  - Use reputable third-party services.

- **Other non-negotiables:**
  - No fabricated testimonials or results.
  - Every CTA must use the same booking link.
  - Website must be responsive.
  - Keep the project simple and maintainable.
  - Do not publish unfinished or unapproved content.

### Preferences

- **Preferred tools:** Claude Code, Vercel, Calendly.
- **How simple it should be:** Keep the website simple in functionality but high-quality in design and presentation.
- **Design or coding preferences:**
  - Prioritize visual quality and professional presentation.
  - Use clean, maintainable code.
  - Avoid unnecessary dependencies.
  - Recommend the simplest technical implementation that achieves the desired result.
  - Ask before introducing paid tools or unnecessary complexity.

### Project structure

- Follow CLAUDE.md Part 1:
  - directives/ for SOPs.
  - execution/ for scripts.
  - .tmp/ for intermediates.
- Review the existing project before making changes.
- Do not overwrite or remove existing files without understanding their purpose.
- Keep existing files or systems that must keep working intact.

## 8. Definition of Done

- **3–6 measurable success criteria:**

  1. A complete, professional website is built with a clear hero, social proof, services, and booking CTA.
  2. Every CTA directs to the same verified Calendly discovery-call booking URL.
  3. The website works correctly on desktop and mobile.
  4. The website is successfully deployed on Vercel and accessible through Levris.dev.
  5. All navigation, links, images, and interactive elements function correctly.
  6. All published claims and social proof are accurate and approved.

- **How success is tested or shown:**
  - Test the website on desktop and mobile.
  - Test every CTA and verify the booking page opens correctly.
  - Check all navigation links and assets.
  - Verify the deployed website and custom domain.
  - Report which tests actually ran and their results.

## 9. Failure Conditions

- **Unacceptable outcomes:**
  - A generic, unfinished, or unprofessional-looking website.
  - Broken links or CTA buttons.
  - Invented testimonials, clients, or results.
  - Unnecessary features that complicate the website.
  - Website published without approval of the final content.
  - Unexpected paid services or subscriptions.
  - A website that is not accessible through the intended custom domain.

- **Important edge cases:**
  - Missing images or unavailable assets.
  - Calendly booking URL not yet configured.
  - Custom domain or DNS configuration issues.
  - Mobile layout problems.
  - Missing or unapproved business information.

- **When information is missing:**
  - Ask me before making assumptions about business information, branding, claims, and website copy.
  - For technical decisions, recommend the simplest practical solution and briefly explain why.

- **When an AI result is uncertain:** Not applicable.

- **When an integration or step fails:**
  - Explain the issue.
  - Identify the cause if possible.
  - Recommend a practical fix.
  - Do not silently skip failed steps.

- **Actions that need my approval:**
  - Major design or architectural decisions.
  - Purchasing subscriptions or paid services.
  - Domain or DNS changes.
  - Publishing the website.
  - Publishing any claims, testimonials, or business information that I have not approved.
  - Any destructive changes to existing project files.

---

# Instructions to Claude Code

Follow CLAUDE.md Part 1 throughout. Do not build everything at once.

1. **Understand.** Review this brief and the existing project files. Summarize the website's purpose, intended audience, services, design requirements, constraints, and success criteria.

2. **Clarify.** Before building, ask me focused questions about anything that remains undecided. Prioritize:
   - Brand identity, logo, and visual direction.
   - Website messaging and headline.
   - Services and how they should be presented.
   - Social proof and legitimate experience.
   - About section and business information.
   - Design references and preferences.
   - Calendly setup and booking questions.

   Ask up to five focused questions at a time. Do not ask questions already answered in this brief.

3. **Recommend.** If I don't know a technical answer, recommend the simplest practical option. Explain trade-offs briefly. Use current official documentation when technical research is needed.

4. **Plan.** Present a simple development plan with stages, dependencies, and the riskiest components. Wait for my approval before major changes.

5. **Build.** Build in stages. Prioritize the website's visual quality, functionality, responsive layout, and booking experience. Test each stage against the Definition of Done.

6. **Set up the project files:**
   - Write Part 2 of CLAUDE.md (10–15 lines, condensed from this brief).
   - Write one directive per workflow in directives/ using the SOP template.
   - Add each directive to the Part 3 index.
   - Create .env.example with required secret names where applicable.
   - Keep the project structure organized.

7. **Report.** Explain what was built, which tests actually ran, their results, remaining limitations, deployment status, and next steps.

**Important:** Start by summarizing your understanding of this project and asking your most important questions. Do not immediately begin coding. Help me make the remaining decisions before implementation.
