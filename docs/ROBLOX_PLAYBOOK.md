# Roblox Development Playbook

**Status:** Research-backed pre-production baseline
**Research refreshed:** 2026-12-01
**Purpose:** A persistent decision framework for designing, building, testing, and operating an original Roblox game. This is not a promise of virality or a substitute for playing with real users.

## 0. How to use this document

Every future design or implementation pass must:

1. Read this playbook before choosing a game idea or adding systems.
2. Check the current [Roblox Discovery documentation](https://create.roblox.com/docs/discovery) before making algorithm claims; ranking signals can change.
3. Separate evidence from opinion using these labels:
   - **[Official]** — Roblox documentation or Roblox product staff.
   - **[Practitioner]** — a developer's reported experience; useful, but not universal proof.
   - **[Design target]** — our internal hypothesis to playtest, not a Roblox rule.
   - **[Observation]** — a visible pattern in another game; correlation does not establish why it succeeded.
4. Never invent metric thresholds, algorithm secrets, player research, playtest results, or Studio results.
5. Optimize for player value rather than exploiting a metric. A game that people understand, enjoy, and choose to revisit is the strategy.

## 1. The product philosophy

### Simple to explain, satisfying to repeat, deep enough to return to

A three-word pitch such as **“Buy, grow, repeat”** is a clarity test, not a requirement that every title have exactly three words. The pitch must describe what the player actually does. Depth should appear after the first successful loop, not before it.

Our order of operations is:

> **Promise → action → feedback → reward → meaningful upgrade → new choice → social story → reason to return**

Non-negotiables:

- **Fun before feature count.** More currencies, pets, passes, and menus cannot rescue a weak interaction.
- **Clarity is not shallowness.** Keep the entry simple; layer decisions and mastery over time.
- **Familiar convention, original twist.** Use genre conventions to reduce explanation, but give players a reason to choose this game instead of the established leader.
- **Social by design.** Other players should create cooperation, competition, spectacle, or stories—not merely populate a lobby.
- **Mobile is a first-class input.** Touch, screen size, performance, and interruptions shape the design from the start.
- **Every claim must survive a playtest.** Watch unfamiliar players without coaching them.
- **No guarantee of a front-page result.** Discovery is personalized and competitive; nobody can ethically promise a viral outcome.

## 2. What the current recommendation documentation actually says

### 2.1 Retrieval and ranking are different

[Official] Roblox describes two stages for Home's **Recommended for You (RFY)** surface:

- **Retrieval** selects candidate experiences using signals including engagement, retention, and monetization. Plays from sources such as search, friends, sponsored ads, curation, and external sharing can help an experience become eligible for consideration.
- **Ranking** personalizes candidates for each user. RFY distribution depends on the subsequent behavior of users organically acquired through RFY. Roblox says engagement, retention, and monetization from users first acquired through ads or other non-RFY sources do not become RFY ranking signals.

Therefore, acquisition can help create an initial audience, but buying traffic does not substitute for a game that RFY-acquired players enjoy.

Source: [Roblox — Discovery](https://create.roblox.com/docs/discovery)

### 2.2 Signals and their priority

[Official] At the 2026-12-01 research refresh, Roblox lists:

| Priority | Signal | Design meaning—not a formula to game |
|---|---|---|
| Most important | **Play-through rate (PTR)** | Does an accurate title/icon/thumbnail lead the viewer to play? |
| Most important | **First-play bounce rate** | Do new users leave after a short first session? Documentation exposes buckets below 60 seconds and at 61–180 seconds; these are measurement buckets, not “passing scores.” |
| Most important | **Play days per user** | Does the experience remain worth revisiting across Day 1, Days 2–7, and Days 8–28 windows? |
| Most important | **Playtime per user** | Is there enough enjoyable activity and depth? Roblox caps this signal at 60 minutes per user, per game, per day. |
| Important | **Intentional co-play days per user** | Do users deliberately return with friends? |
| Important | **Qualified play sessions per user** | Do clicks become meaningful sessions rather than accidental entries or quick bounces? |
| Important | **Spend days per user** | Do players find continuing value in purchases? |
| Important | **Robux spent per user** | Is monetization useful enough to sustain spending? |

There is **no single public ranking formula or one magic KPI**. Roblox also states that similar-game benchmarks are comparison tools, not direct discovery signals. Impressions can change because of algorithm updates, seasonality, total Home traffic, and competing games—even when one game's metrics stay flat.

Sources: [Discovery](https://create.roblox.com/docs/discovery), [Discovery FAQ](https://create.roblox.com/docs/discovery-faq), [Analytics](https://create.roblox.com/docs/production/analytics)

### 2.3 Important corrections to common advice

| Claim | Verdict |
|---|---|
| “QPDR is the one metric that drives everything.” | **Outdated/unsupported.** Roblox's June 2026 Q&A says QPDR was replaced by PTR and first-play bounce as immediate first-session signals, alongside the other longer-horizon signals. |
| “Thirty seconds is Roblox's official retention cutoff.” | **False.** Thirty seconds is a useful design heuristic for demonstrating value. The public bounce buckets are below 60 seconds and 61–180 seconds; no public “30-second pass” rule is documented. |
| “Only D1 retention matters.” | **False.** Early experience matters, but current documentation also emphasizes Days 2–7 and Days 8–28 play days/playtime and other signals. |
| “Ads directly buy organic ranking.” | **False.** Ads and RFY ranking are separate. Use acquisition to test and build a community, not as a substitute for product quality. |
| “A low-performing launch permanently bans the game.” | **Unsupported.** Roblox's FAQ says signals use moving windows and games continue to be tested; improvements can change later distribution. |
| “More updates automatically mean more impressions.” | **Unsupported.** Updates influence player behavior; the resulting engagement and retention matter. An update that confuses players can hurt. |
| “Copy this year's hit and add more features.” | **Bad product strategy.** A clone has no compelling answer to “why play this instead?” and inaccurate derivative packaging can also damage trust. |

Sources: [Roblox Creators algorithm Q&A transcript](https://create.roblox.com/docs/videos/recommended-for-you-algorithm-q-a), [Discovery FAQ](https://create.roblox.com/docs/discovery-faq)

## 3. Concept selection: what to create—and what not to create

### 3.1 The concept one-pager

Do not open Studio until the concept can answer all of these:

1. **Player fantasy:** Who does the player become, and what desirable thing do they do?
2. **Three-to-seven-word action pitch:** Use verbs. Example format: “Catch, race, upgrade.”
3. **First visible action:** What can the player do without reading a paragraph?
4. **Core interaction:** Which input is repeated, and why is it tactile or interesting?
5. **Instant feedback:** What motion, sound, number, world change, or reaction confirms success?
6. **First reward:** What does the player earn on their first loop?
7. **Progression choice:** What can they change, equip, unlock, or pursue next?
8. **Original twist:** What can this game offer that its closest competitor cannot?
9. **Social story:** What might a player excitedly describe or clip afterward?
10. **Return reason:** What meaningful state, goal, event, or social commitment awaits next session?
11. **Production reality:** Can we repeatedly produce the required content at high quality?
12. **Mobile feasibility:** Does the interaction remain clear and comfortable on a small touch screen?
13. **Trust and safety:** Is the loop age-appropriate, non-deceptive, and respectful of player time and purchases?
14. **Originality/IP:** Are the name, characters, art, audio, and premise ours or properly licensed?

### 3.2 Scorecard

Score each item from **0 (absent)** to **2 (clear and demonstrated)**. A score is a discussion aid, not a success prediction.

| Dimension | 0 | 1 | 2 |
|---|---|---|---|
| Verb clarity | Cannot explain | Needs a paragraph | Understood from a short verb phrase |
| First-action clarity | Player must read | Some prompting | Action is visually obvious |
| Tactile fun | No satisfying interaction | Functional | Enjoyable even with greybox art |
| Feedback | Easy to miss | Basic | Layered, readable, proportionate |
| Progression | Number only | Linear unlocks | New options, expression, or mastery |
| Original twist | Reskin | Small variation | Strong reason to switch games |
| Social value | Lobby only | Chat/co-presence | Players create stories or value together |
| Return value | Empty daily reward | New grind | Meaningful persistent goal or anticipation |
| Scope | Unfinishable | Risky | Small loop with expandable content |
| Mobile fit | Desktop-only thinking | Usable | Designed and tested for touch |
| Packaging | Generic/misleading | Clear | Distinct, accurate, instantly readable |
| Production identity | Asset soup | Mixed style | Coherent art, writing, UI, and sound |

**Gate:** Do not proceed with a zero in first-action clarity, tactile fun, scope, or mobile fit. Do not use the total score to hide a weak core interaction.

### 3.3 Build the smallest complete experience first

**Prototype:**

- One location and one primary interaction.
- One complete action → reward → upgrade loop.
- Placeholder geometry and temporary but intentional UI.
- One first-session objective and one visible next goal.
- A second player if social behavior is part of the promise.

**Delay until the loop is proven:**

- Trading, guilds, ranked modes, battle passes, multiple worlds, elaborate rebirth stacks, ten currencies, large pet rosters, daily shops with hundreds of items, cinematic lore, and complex crafting.
- Any feature whose main justification is “other popular games have it.”
- Final-quality maps and large asset sets before greybox playtests.

**Do not build:**

- A mandatory login reward calendar before gameplay.
- A long unskippable intro, separate solo tutorial place, or text wall.
- A shop prompt before the player understands the value of the item.
- A system that depends on exploit-prone client-reported currency, damage, ownership, or rewards.
- A direct clone of another game's characters, branding, assets, or distinctive presentation.
- Random free-model scripts without a full security review.

Roblox itself recommends paper and Studio prototyping to find the fun and detect design or technical flaws early: [Prototyping](https://create.roblox.com/docs/production/game-design/prototyping).

## 4. Core loop and progression

### 4.1 Three layers required by the design

[Official] Roblox divides a core loop into minute-to-minute interaction, the most repeated set of actions, and the progression engine. For our production work, express that as:

1. **Verb:** The physical or tactical thing the player repeatedly does.
2. **Loop:** The repeatable sequence that turns that verb into progress.
3. **Engine:** The upgrades and goals that make the next repetition meaningfully different.

Source: [Core loops](https://create.roblox.com/docs/production/game-design/core-loops)

A useful design worksheet:

```text
While exploring/using [minute-to-minute interaction]
the player repeatedly [core action]
which produces [immediate feedback + resource/state change].
They spend/use that result on [meaningful choice]
which changes [future action, strategy, expression, or access]
and reveals [next aspirational goal].
```

### 4.2 Nested loops

[Design target] Each layer must serve the same fantasy rather than becoming unrelated menu work:

| Time horizon | Question the game answers |
|---|---|
| Seconds | Was that input responsive and satisfying? |
| 30–90 seconds | Did I complete something and see my power/state change? |
| Several minutes | Which upgrade or route do I choose next? |
| One session | What memorable goal, surprise, or social moment did I reach? |
| Across days | What identity, collection, mastery, world state, or friendship am I invested in? |

### 4.3 Progression must change play, not only inflate numbers

Good progression can unlock:

- A new decision, combo, route, tool, or risk/reward tradeoff.
- Visible world transformation or self-expression.
- A new way to cooperate or compete.
- A short-term goal that also advances a visible long-term aspiration.

Weak progression only increases the cost and reward numbers while the player repeats exactly the same solved action. If exponential numbers are used, test readability, economy sinks, content exhaustion, and whether new players still feel agency.

### 4.4 Retention responsibilities by horizon

[Official] Roblox's retention guidance associates:

- **D1:** core loop, first-time user experience, and performance.
- **D7:** clear goals, content variety, and balanced progression.
- **D30:** continued content, social systems, and an ending/long-term structure.

Source: [Retention](https://create.roblox.com/docs/production/analytics/retention)

A daily reward is not a retention strategy by itself. The player should return to something they already value.

## 5. First-time user experience (FTUE)

### 5.1 Our first-session targets

These are **[Design targets]**, not official Roblox cutoffs. Tune them to the genre and observed users.

| Target time | Player experience | What to remove |
|---|---|---|
| Before joining | Icon/title/video accurately promise the real fantasy and action | Misleading rarity, features, or imagery |
| 0–5 seconds after control | Player sees their avatar, the important place/object, and one obvious objective | Loading stalls, spawn confusion, forced shop, modal wall |
| 5–15 seconds | Player performs the first meaningful input | Movement tutorials for standard controls unless testing shows need |
| 15–30 seconds | Strong visual/audio feedback confirms the action and produces progress | Delayed or ambiguous response |
| By ~45–60 seconds | Player completes one safe, satisfying loop and receives a reward | Failure states that permanently block the first loop |
| By ~90 seconds | Player makes or sees a meaningful upgrade and the next aspirational goal | Ten equally prominent currencies and menus |
| Following minutes | Player repeats with a small variation, choice, or social moment | Unrelated feature lectures |
| Before natural exit | Player knows what their next session can advance | Guilt, deceptive countdowns, or punishment as the main hook |

### 5.2 Tutorial rules

[Official] Roblox recommends teaching essentials, getting to fun quickly, and leaving players wanting more. It specifically highlights visual elements, contextual tutorials, and timed hints.

Implementation rules:

- Teach **one action in the context where it is used**. Require the player to perform it; do not merely describe it.
- Prefer an in-world highlight, arrow, ghost demonstration, icon, or short objective over dialogue.
- Keep the primary objective persistent until completed so exploration does not permanently lose the player.
- Add a timed hint only after inactivity or a failed attempt. Do not punish fast learners with unnecessary handholding.
- Make the first loop safe. If failure is essential later, remove or soften it during the first successful demonstration.
- Let returning players bypass onboarding and preserve completion state.
- Introduce shops, trading, advanced currencies, and secondary systems only when relevant.
- Do not isolate new users from friends merely to run a tutorial.

Sources: [Onboarding](https://create.roblox.com/docs/production/game-design/onboarding), [Onboarding techniques](https://create.roblox.com/docs/production/game-design/onboarding-techniques)

### 5.3 Evidence over intuition

Roblox Developer Relations' **Plant** case study reported a 70.48% drop between entering the farm and planting a seed. The effective intervention was an icon over pots showing that seeds could be planted there. The lesson is not “icons fix every game”; it is to locate the exact funnel drop, diagnose it through observation, and test the smallest relevant fix.

Source: [Roblox Staff — Improving Onboarding through Funnel Events](https://devforum.roblox.com/t/improving-onboarding-through-funnel-events/3064458)

### 5.4 Unfamiliar-player test

For each tester who has not seen the project:

1. Do not explain the game or controls.
2. Record screen and, with permission, their spoken thoughts.
3. Note the exact time and location of every hesitation, misclick, question, death, and exit.
4. Ask afterward: “What did you think the goal was?”, “What were you trying next?”, and “What would you tell a friend this game is?”
5. Classify causes as promise mismatch, unclear goal, unclear input, blocked action, weak feedback, weak reward, performance, or lack of interest.
6. Fix the earliest and largest verified problem before adding new content.

## 6. UI, UX, VFX, SFX, and “game feel”

### 6.1 UI hierarchy

[Official] Roblox emphasizes prioritization, attention, visual language, conventions, and consistency. Its UI guidance recommends contextual information instead of overwhelming players with every possible control.

At spawn, the HUD should normally need only:

- The current primary objective.
- The resource or state needed for the next decision.
- The input/action prompt.
- A restrained path to settings.

Everything else must earn its screen space. Use familiar Roblox patterns where appropriate, but keep a consistent original visual identity.

Source: [UI and UX design](https://create.roblox.com/docs/production/game-design/ui-ux-design)

### 6.2 Cross-platform and accessible by construction

- Design the smallest phone layout first, then scale up.
- Keep critical controls inside safe areas and clear of Roblox's own UI.
- Use scalable layouts, text constraints, legible contrast, and device emulation.
- Make every essential action available to touch, mouse/keyboard, and gamepad where those platforms are supported.
- Update prompts when the active input changes; prefer Roblox's Input Action System and input-aware labels.
- Do not rely on color alone; pair color with shape, icon, text, or pattern.
- Do not rely on sound alone; duplicate essential warnings visually.
- Support reduced motion, preferred text size/transparency, independent volume controls, and subtitles/captions where relevant.
- Use appropriately sized touch targets and test actual thumbs, not only a mouse in emulation.

Sources: [Cross-platform development](https://create.roblox.com/docs/projects/cross-platform), [Adaptive design](https://create.roblox.com/docs/production/publishing/adaptive-design), [Accessibility](https://create.roblox.com/docs/production/publishing/accessibility)

### 6.3 Feedback stack

Every important action should have an intentional, proportionate subset of:

1. **Anticipation:** pose, charge, highlight, or short wind-up.
2. **Contact:** responsive animation, impact frame, particles, world reaction, or controlled camera response.
3. **Confirmation:** concise SFX, haptic where suitable, number/state change, or UI response.
4. **Reward:** visible item/progress change with stronger treatment for rarer outcomes.
5. **Next affordance:** the upgraded object or next goal becomes visibly available.

Rules:

- The world reaction should remain understandable with music muted.
- Big rewards need a hierarchy; do not play the same explosion for every coin.
- Avoid stacking loud one-shots, uncontrolled pitch, constant camera shake, and full-screen flashes.
- UI press feedback should be immediate; decorative tweens must not delay input.
- Use variation without making outcomes inconsistent or hard to read.
- Test on phone speakers, headphones, muted audio, reduced motion, and low graphics.

Roblox's audio guidance likewise describes immediate gameplay and UI feedback and multiple forms of sensory confirmation: [Add 2D audio](https://create.roblox.com/docs/tutorials/use-case-tutorials/audio/add-2D-audio).

### 6.4 Human-directed presentation

“Polished” does not mean maximal particles or generic smooth tweens. It means intentional choices:

- One coherent palette, type scale, icon family, corner radius, stroke weight, easing language, and material style.
- Short, specific player-facing verbs instead of filler copy.
- Custom compositions and silhouettes that remain readable on a phone.
- No inconsistent asset-pack art, placeholder text, meaningless badges, or decorative UI that competes with the objective.
- Manual review of every screen and first-session transition.
- Real player observations determine what feels clear; the developer's familiarity is not evidence.

## 7. Social and viral design

### 7.1 Build stories, not invite spam

[Official] Roblox describes social play as a source of emergent content and warns against obstructing social interaction. Intentional co-play is also an RFY signal.

Useful social mechanics can include:

- A shared problem with complementary actions.
- Visible creations or transformations that naturally prompt comparison.
- Low-risk opportunities to help, gift, teach, or show off.
- Rivalry with clear counterplay and protection from overwhelming griefing.
- Events whose outcomes are worth clipping because they vary, not because a reward is contingent on posting.

Invite prompts belong **after** a player has experienced value. Never make core progression dependent on recruiting others or on deceptive engagement rewards.

Source: [Design for Roblox](https://create.roblox.com/docs/production/game-design/design-for-roblox)

### 7.2 Lessons and limits of hit-game case studies

| Game | Supported observation | What we should learn | What we must not conclude |
|---|---|---|---|
| **Grow a Garden** | In a GamesBeat interview, Janzen “Jandel” Madsen emphasized a universally understandable farming theme, persistent/offline growth, and weekly live updates after his team joined. | A simple fantasy can support anticipation between sessions; live-service cadence can expand an already promising product. | “Weekly updates” or “offline progress” alone will reproduce its growth. The interview is self-reported and does not isolate causation. |
| **Steal a Brainrot** | Its official Roblox description teaches “Buy a Brainrot,” “Steal Brainrots from other players,” “Generate money,” and “Rebirth.” | A short action pitch can combine acquisition, income, progression, and player conflict without a long explanation. Actual onboarding, balance, and the current build still require direct observation. | Copying meme characters or making loss more punishing will automatically create retention. Trend/IP risk and negative player experiences matter. |
| **Blox Fruits** | Its official description centers on training as a swordsman/fruit user, fighting enemies and bosses, and sailing across the ocean to find secrets. | A repeatable combat loop can carry long-term build goals and exploration, but this is a very different scope from a small prototype. | A new project should launch with years of accumulated content or imitate its grind. |

Case-study sources: [GamesBeat — Grow a Garden interview](https://gamesbeat.com/janzen-madsen-interview/), [official Steal a Brainrot description](https://www.roblox.com/games/109983668079237/Steal-a-Brainrot), and [official Blox Fruits description](https://www.roblox.com/games/2753915549/Blox-Fruits). These observations do not establish that the listed features caused ranking or revenue.

## 8. Return design and live operations

### 8.1 Healthy reasons to return

- Persistent creation or world state that visibly advances.
- A goal the player knowingly chose and nearly reached.
- New decisions or mastery, not merely a larger reward claim.
- Planned social play or a community moment.
- Honest, clearly communicated content updates.
- Offline progress that is capped/balanced and supplements rather than replaces active play.

Avoid using fear of loss, opaque timers, or punishing streak breaks as the primary retention mechanism. Any timed system must be understandable and appropriate for the audience.

### 8.2 Sustainable update rule

An update should do at least one of these:

- Improve the core interaction or first-session clarity.
- Add a meaningful choice to the existing loop.
- Create a fresh social story.
- Fix a measured progression/economy problem.
- Add content that the team can produce without damaging quality.

Do not stack disconnected systems to make an update look large. Roblox's retention documentation suggests smaller updates to existing mechanics every 2–4 weeks and larger features every 2–3 months as general guidance, while Grow a Garden's practitioner interview describes weekly updates. These are not mandatory cadences; choose one the team can sustain and measure.

## 9. Monetization without destroying the product

[Official] Roblox recommends considering monetization from the start, providing a mix of durable and consumable options, making item value easy to understand, and analyzing payer conversion, ARPPU, and ARPDAU.

Our rules:

- Design possible paid value early, but **prove retention before scaling monetization or acquisition**.
- Let players understand the core game and the item's value before presenting a purchase.
- Prefer cosmetics, expression, meaningful convenience, and content that respects non-paying players.
- Clearly disclose price, duration, quantity, and gameplay effect. No fake discounts or misleading buttons.
- Do not make the early game deliberately miserable to sell relief.
- Avoid pay-to-win mechanics where they destroy competition or social trust.
- Keep paid and earned economies measurable with economy events and a purchase funnel.
- Process purchases and rewards with durable, idempotent server-side receipt handling.
- Judge monetization alongside retention and player sentiment, not revenue alone.

Source: [Monetization analytics and guidance](https://create.roblox.com/docs/production/analytics/monetization)

## 10. Analytics and experimentation plan

### 10.1 Instrument before external traffic

[Official] Roblox funnel events are sent from the **server** and work in **published games**, not from Studio/client calls. Log a step when the server verifies completion, use stable human-readable names, and account for the global analytics rate limit.

Proposed onboarding funnel (rename to actual mechanics):

| Step | Server-verified event | Diagnostic question |
|---|---|---|
| 1 | Player joined | Did the acquired user enter? |
| 2 | Character ready / control available | Did loading/spawning succeed? |
| 3 | First core action accepted | Was the first action discovered and functional? |
| 4 | First loop reward granted | Did the player complete the basic loop? |
| 5 | First upgrade or meaningful choice applied | Did reward turn into progress? |
| 6 | Second loop completed | Is the loop repeatable beyond forced instruction? |
| 7 | Next aspirational goal revealed/unlocked | Does the player know what to pursue? |

Do not add timestamps as changing funnel names. Keep a separate version/custom field strategy consistent with current AnalyticsService limits, and select the correct date range after changing steps.

Also implement where relevant:

- **Custom events:** core action usage, social action, failure reason, content completion.
- **Economy events:** every major source and sink, transaction type, SKU, and resulting balance.
- **Recurring shop funnel:** opened → item understood/selected → purchase prompt → completed.
- **Progression funnel:** unlock and abandonment points across longer-term play.

Sources: [Funnel events](https://create.roblox.com/docs/production/analytics/funnel-events), [Event types and limits](https://create.roblox.com/docs/production/analytics/event-types)

### 10.2 Read metrics together

| Symptom | First hypotheses | Next evidence |
|---|---|---|
| Low PTR | Weak/inaccurate packaging, wrong audience, poor icon readability | Source-level impressions/PTR and thumbnail segments |
| High early bounce | Promise mismatch, slow join, spawn confusion, bad first action, performance | First-session curve, device/source segment, funnel steps 1–3 |
| Good first action, low loop completion | Interaction blocked, feedback/reward unclear, excessive difficulty | Steps 3–4 plus observed playtests |
| Good tutorial completion, low organic second loop | Tutorial is forced but the loop itself is not motivating | Step 6, session curve, player interviews |
| Healthy D1, weak later play days | Progression exhaustion, no medium-term goals, weak social return value | Cohorts, progression distribution, content usage |
| Good engagement, weak monetization | Poor item value/clarity or no useful audience-fit offer | Purchase funnel, payer segments, economy |
| Revenue rises while retention falls | Monetization may be damaging player value | Cohorts, complaints, purchase exposure; roll back if needed |

Always segment by acquisition source, new/returning user, platform, and relevant cohort before blaming a design change.

### 10.3 Experiment discipline

1. Write one hypothesis and one primary success metric before the change.
2. Define guardrails such as bounce, session time, retention, errors, and monetization complaints.
3. Change one meaningful variable where practical.
4. Use Roblox Experiments for causal A/B measurement when available and appropriately powered.
5. Do not call normal day-to-day metric movement “proof.” Account for cohort maturation and acquisition mix.
6. Keep a decision log: hypothesis, variant, dates, sample, result, limitations, and action.

Roblox supports onboarding, progression, monetization, and custom-metric experiments: [Experiments](https://create.roblox.com/docs/production/experiments).

## 11. Engineering quality is retention work

### 11.1 Server authority and validation

- The server owns currency, inventory, rewards, damage outcomes, purchases, trades, and progression.
- Treat every remote argument as hostile: validate type, structure, finite numeric values, bounds, permissions, distance, current state, and cooldown.
- Rate-limit client-triggered actions and limit what any remote can modify.
- Never trust a client-reported price, reward, item ownership, or onboarding completion.

Sources: [Client-server boundary](https://create.roblox.com/docs/scripting/security/client-server-boundary), [Security tactics](https://create.roblox.com/docs/scripting/security/security-tactics)

### 11.2 Persistence and purchases

- Keep a server-local profile during play; save periodically, on leave, on shutdown, and at critical checkpoints.
- Use bounded retries with backoff/jitter and ordered per-key requests.
- Prefer `UpdateAsync` where current state matters.
- Use session locking to prevent stale cross-server overwrites and duplication.
- Never overwrite an existing profile with defaults after a load failure.
- Process developer-product purchase IDs exactly once and persist receipt handling safely.
- Use a separate test universe/data environment so test data never contaminates production.

Sources: [Data store best practices](https://create.roblox.com/docs/cloud-services/data-stores/best-practices), [Player data and purchasing](https://create.roblox.com/docs/cloud-services/data-stores/player-data-purchasing)

### 11.3 Performance and reliability

- Profile on real mid/low-range mobile hardware, not only a development PC.
- Measure consistent frame times with MicroProfiler and inspect memory, networking, and script activity.
- Run an extended mobile session to reveal thermal throttling.
- Keep initial replicated content lean; avoid unnecessary per-frame work and high-frequency replicated state.
- Test streaming, respawn, rejoin, two-player races, lag/packet loss, shutdown, DataStore failure, and empty servers.
- Clean up connections and per-player state to avoid leaks.

Sources: [MicroProfiler](https://create.roblox.com/docs/performance-optimization/microprofiler), [Improve performance](https://create.roblox.com/docs/performance-optimization/improve), [Hardware testing](https://create.roblox.com/docs/performance-optimization/test-on-hardware)

## 12. Production gates

### Gate A — Concept

- One-page concept and scorecard complete.
- Closest competitors and our original twist named honestly.
- Core action can be prototyped at our actual team scope.
- Packaging and gameplay make the same promise.

### Gate B — Greybox

- One complete loop works from spawn through reward and upgrade.
- First objective needs no developer explanation in observed tests.
- Core action remains enjoyable after repeated use.
- Mobile controls are functional.
- No critical server-authority flaw exists.

### Gate C — Vertical slice

- Intentional UI/VFX/SFX and coherent visual identity cover the whole first session.
- First-session funnel and economy events are implemented server-side.
- Save/rejoin and purchase failure behavior are tested.
- Social promise works with real multiple players if applicable.
- Real-device performance is acceptable and stable.

### Gate D — Closed test

- Unfamiliar players complete the first loop without coaching.
- Largest early funnel drops have documented fixes and retests.
- D1/session performance is compared with Roblox's **similar-game benchmarks**, not invented universal targets.
- Progression and empty-server behavior are viable.
- No critical errors, data loss, duplication, or inaccessible core input remains.

### Gate E — Acquisition/launch

- Retention and engagement are healthy enough that new traffic can teach us something useful.
- Title, icon, thumbnail, and gameplay video accurately depict the current build.
- Analytics source segmentation and date ranges are configured.
- A rollback plan and sustainable update plan exist.
- Monetization is transparent and does not interrupt first value.

### Gate F — Live operation

For every update, record:

- Player problem being solved.
- Expected behavior change and guardrails.
- Analytics/funnel changes.
- Device, multiplayer, persistence, and purchase tests.
- Cohort results and next decision.

## 13. Definition of “done” for any feature

A feature is not done when the script runs once. It is done when:

- Its player purpose and connection to the core loop are explicit.
- Touch, keyboard/mouse, and applicable gamepad flows work.
- Server validation, failure handling, cleanup, and persistence are covered.
- Feedback is readable with sound off and does not rely only on color.
- Empty/full server, respawn, rejoin, latency, and failure cases are tested as relevant.
- Real-device performance has no newly introduced critical spike or leak.
- Analytics are verified in a published test environment where applicable.
- At least one unfamiliar-player observation supports its clarity, or confusion is documented for follow-up.
- Placeholder copy/assets and debug UI are removed.
- The feature does not add more cognitive load than its value justifies.

## 14. Immediate next steps for this project

1. Restore or supply the missing Studio connector; see [STUDIO_PIPELINE.md](STUDIO_PIPELINE.md).
2. Choose three original concepts and complete the concept one-pager/scorecard for each.
3. Select one based on core-action quality and production reality—not trend alone.
4. Build a greybox with one complete loop and test it with unfamiliar players.
5. Instrument the resulting actual funnel before seeking external traffic.
6. Re-check official discovery documentation whenever making algorithm-sensitive decisions.

The governing question is always:

> **Can a new player immediately do something enjoyable, understand the progress it creates, and have a personal reason to repeat or return—without us explaining the game for them?**
