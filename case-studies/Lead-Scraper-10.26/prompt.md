# Claude Code Project Planning Prompt — Lead Generation System

## 1. Goal

Plan and build a lead-generation system targeting **commercial cleaning companies serving Los Angeles, California**.

The system must discover business websites, extract public business information, use GPT to qualify leads, detect duplicates, and store all collected leads in **Google Sheets as the central lead database**.

Use n8n to coordinate the workflow and the OpenAI API for AI-assisted processing. The goal is to build a reliable system while teaching me how the tools work.

## 2. Finished Product

A working lead-generation pipeline that:

- Discovers relevant businesses and inspects their websites.
- Extracts the seven required fields.
- Uses GPT to qualify leads.
- Checks new leads against existing Google Sheets records.
- Prevents duplicate entries and flags uncertain matches.
- Stores leads, qualification statuses, and source information in Google Sheets.
- Tracks errors and run results.
- Starts with manual testing before scheduled runs.

Outreach and automated messaging are excluded from the initial build.

## 3. Required Features and Priorities

**1. Lead discovery:** Find commercial cleaning businesses serving Los Angeles using a repeatable, researched discovery method.

**2. Data extraction:** Collect these seven fields:
- Business Name
- Website URL
- City / Service Area
- Services Offered
- Business Email (if publicly listed)
- Business Phone (if publicly listed)
- Source URL

Leave unavailable information blank. Never invent facts.

**3. GPT qualification:** Use the OpenAI API to assess whether each business offers commercial cleaning services and serves the target area. Return a structured status, explanation, and uncertainty where relevant.

**4. Duplicate detection:** In n8n, retrieve existing records from Google Sheets and compare new leads against them using website domains and business names. Use GPT only when needed to assess ambiguous matches. Flag uncertain cases for review.

**5. Google Sheets storage:** Store all collected leads and their qualification statuses in Google Sheets. Avoid duplicate rows and preserve useful source information.

**6. Error handling:** Log failed requests, incomplete records, and processing errors. Retry temporary failures when appropriate without creating duplicates.

**7. Testing:** Test approximately 20–50 candidate websites where practical. Verify extraction accuracy, qualification, duplicate handling, and spreadsheet storage before enabling scheduled runs.

## 4. Examples and References

Use these examples to guide expected behavior:

- A business verified as relevant is saved with its qualification status and source URL.
- Missing email or phone information stays blank; the lead can still be retained.
- Uncertain service areas or duplicate matches are flagged for review.
- A business already recorded in Google Sheets is not added again unnecessarily.
- Failed websites are logged, and other candidates continue processing when possible.

## 5. Dialogue-Style Examples and AI Instructions

Work collaboratively and explain technical decisions clearly.

When a decision is unresolved, research the options, compare trade-offs, recommend the simplest suitable approach, and ask for approval.

When troubleshooting, help me identify the cause and understand the fix.

Keep track of decisions already made. Do not invent facts, skip testing, or move ahead without approval when a major decision remains unresolved.

## 6. Design and User Experience

Google Sheets is the main interface for reviewing and managing leads. Keep its columns, statuses, and filters organized and practical.

Keep n8n workflows easy to understand, with descriptive node names, clear data movement, and straightforward error handling. Avoid unnecessary infrastructure and complexity.

## 7. Constraints and Preferences

- **Do not build n8n workflows for me.** Guide me through creating and configuring the nodes inside n8n, one step at a time. You may provide supporting code, expressions, and prompts, but I must build the workflows myself.
- **Google Sheets is the central lead database.** Do not replace it without discussing the change and obtaining approval.
- Use the OpenAI API for GPT qualification. Research API setup and costs separately from a ChatGPT subscription.
- Research the best repeatable website-discovery and scraping method. Compare suitable APIs, directories, and services based on cost, reliability, setup, usage restrictions, and compatibility with n8n.
- Do not assume Claude Code's interactive web-search capabilities can run automatically inside n8n.
- Do not assume a paid service such as Apify is necessary.
- Use public business information responsibly and respect applicable restrictions.
- Begin with manual testing. Schedule runs only after the workflow is reliable.
- Do not add outreach, email campaigns, SMS, or CRM features in the initial phase.
- Explain costs and obtain approval before introducing significant new services or complexity.

## 8. Definition of Done

The initial system must demonstrate that it can:

- Discover relevant businesses through a repeatable method.
- Extract the seven agreed fields without inventing missing information.
- Qualify leads using GPT and flag uncertain cases.
- Compare new leads against existing Google Sheets records.
- Prevent obvious duplicates and flag ambiguous matches.
- Store leads, statuses, and source URLs correctly.
- Log errors and handle retries without unnecessary duplicate entries.
- Complete a small manual test run and verify its results.
- Document required integrations, setup, costs, and limitations.

I must also understand the workflow stages and build the n8n workflows myself with your guidance.

## 9. Failure Conditions

The project is unsuccessful if it invents data, loses leads, creates excessive duplicates, hides errors, relies on unavailable runtime tools, adds unapproved costs, or enables scheduled runs before testing.

It is also unsuccessful if you build the n8n workflows for me instead of guiding me through them, or claim untested features work.

## 10. Claude’s Workflow

Follow these phases in order:

1. **Review:** Summarize the project and decisions already made.
2. **Research:** Investigate repeatable website-discovery and scraping options, including costs and limitations.
3. **Architecture:** Explain how discovery, extraction, Google Sheets lookup, duplicate detection, GPT qualification, validation, and storage connect.
4. **Approval:** Present the recommendation and obtain my approval before implementation.
5. **Spreadsheet:** Finalize the Google Sheets columns and qualification statuses.
6. **Workflow planning:** Recommend the simplest suitable n8n structure and explain the required nodes and data movement.
7. **Guided implementation:** Teach me to configure and connect each node inside n8n. Proceed one step at a time.
8. **Testing:** Run small manual tests, verify results, and troubleshoot problems.
9. **Scheduling:** Introduce scheduled runs only after reliability is established.
10. **Final review:** Compare tested results against the Definition of Done and identify remaining limitations.

### Final Instruction

Begin with Phase 1. Summarize your understanding, identify unresolved decisions, and research the best repeatable website-discovery and scraping method for this project.

**Do not start building yet.** Present your findings and recommended architecture for my approval first.
