# Roblox Research Log

**Research pass:** 2026-12-01
**Method:** Live web searches followed by direct retrieval of primary documentation, Roblox Staff forum material, official Roblox Creators video captions, a named-developer interview, and selected reporting.
**Output:** [ROBLOX_PLAYBOOK.md](ROBLOX_PLAYBOOK.md)

## 1. Research standard

This pass deliberately separates:

1. **Current platform facts** — primarily Roblox Creator Hub and Roblox Staff.
2. **Practitioner claims** — attributed interviews and DevForum posts, not universal laws.
3. **Design inferences** — our hypotheses, explicitly labeled in the playbook.
4. **Unknowns** — private ranking weights, player-specific outcomes, causal reasons for any hit's success, and this project's real player behavior.

No private Roblox analytics were available. No claim is made that we played the referenced games during this pass, watched unprovided gameplay recordings, or achieved front-page results. The YouTube material below was reviewed through Roblox's published spoken-caption transcripts and timestamped sections; the written documentation remains authoritative when captions differ.

Low-quality SEO pages, anonymous “algorithm hacks,” and unsourced metric thresholds were not used as the foundation for decisions.

## 2. Search areas covered

Searches included combinations of:

- Roblox discovery, Home Recommendations, RFY, recommendation signals, and Discovery FAQ.
- First-session retention, first 30/60 seconds, onboarding, contextual tutorials, and funnel events.
- Core loops, progression, D1/D7/D30 retention, social/co-play, and live operations.
- UI/UX, mobile/cross-platform design, accessibility, audio feedback, and performance.
- Developer Forum practitioner interviews and onboarding case studies.
- Roblox Creators YouTube sessions on Home Recommendations, ads, and the 2026 algorithm Q&A.
- Grow a Garden developer interviews and public structures of Steal a Brainrot and Blox Fruits.
- Client/server security, DataStore reliability, and AnalyticsService implementation.

## 3. Primary sources actually retrieved

### Discovery and analytics

| Source | What it supported | Limit recognized |
|---|---|---|
| [Roblox — Discovery](https://create.roblox.com/docs/discovery) | Retrieval vs. ranking; personalized RFY; current signal list and relative priorities; organic RFY cohort qualification; explore/expand; seasonality and competition. | No exact weights, guaranteed thresholds, or assurance of impressions. |
| [Roblox — Discovery FAQ](https://create.roblox.com/docs/discovery-faq) | No single signal; retention-first guidance; moving-window retesting; per-user rather than total-value signals; ad/RFY distinctions; current first-session and longer-window interpretation. | Documentation can change; recheck before future algorithm claims. |
| [Roblox — Analytics overview](https://create.roblox.com/docs/production/analytics) | Optimize retention/engagement/monetization before scaling acquisition; monitor D1/D7, session time, conversion, ARPPU and acquisition after updates; similar-game benchmark context. | Similar-game benchmarks are not direct algorithm inputs. |
| [Roblox — Retention](https://create.roblox.com/docs/production/analytics/retention) | Cohort interpretation; D1 core loop/FTUE/performance; D7 progression; D30 content/social/ending-system guidance. | Guidance is broad, not a universal target metric. |
| [Roblox — Engagement](https://create.roblox.com/docs/production/analytics/engagement) | New-user first-session curve and contextual fun; goals and social play. | Cannot diagnose this project without real data. |
| [Roblox — Acquisition](https://create.roblox.com/docs/production/analytics/acquisition) | Accurate metadata, source attribution, and improving product health before acquisition. | Acquisition-source behavior differs and must be segmented. |
| [Roblox — Monetization](https://create.roblox.com/docs/production/analytics/monetization) | Durable/consumable mix, transparent storefront, payer conversion, ARPPU, ARPDAU. | Revenue guidance is not permission to harm retention or player trust. |
| [Roblox — Funnel events](https://create.roblox.com/docs/production/analytics/funnel-events) | Server-only and published-game requirement; step naming, one-time/recurring funnels, exploitation concerns, date-range effects. | Actual funnel names must reflect the eventual game. |
| [Roblox — Event types](https://create.roblox.com/docs/production/analytics/event-types) | Economy, funnel, journey and custom events; global rate and cardinality limits. | Limits should be rechecked during implementation. |
| [Roblox — Experiments](https://create.roblox.com/docs/production/experiments) | A/B testing onboarding, progression, UI, monetization, custom metrics and guardrail interpretation. | A metric movement alone does not always prove a good rollout. |
| [Roblox — Thumbnails](https://create.roblox.com/docs/production/publishing/thumbnails) | Authentic thumbnails/video and Home personalization analytics. | Packaging tests do not fix weak gameplay or misleading expectations. |

### Game design and player experience

| Source | What it supported | Limit recognized |
|---|---|---|
| [Roblox — Core loops](https://create.roblox.com/docs/production/game-design/core-loops) | Minute-to-minute interaction, repeated actions, progression engine. | Does not supply our game's actual loop. |
| [Roblox — Onboarding](https://create.roblox.com/docs/production/game-design/onboarding) | Teach essentials, get to fun quickly, leave players wanting more; early progression, social motivators, starter items; A/B iteration. | “Quickly” is not an official 30-second algorithm cutoff. |
| [Roblox — Onboarding techniques](https://create.roblox.com/docs/production/game-design/onboarding-techniques) | Visual highlights, contextual teaching, timed hints, reduced cognitive load. | Technique choice requires observation and testing. |
| [Roblox Staff — Improving Onboarding through Funnel Events](https://devforum.roblox.com/t/improving-onboarding-through-funnel-events/3064458) | Plant funnel example; 70.48% first-step drop; icon-based intervention; diagnose largest early drop before adding content. | One case study cannot prescribe the same fix or results for another game. |
| [Roblox — Design for Roblox](https://create.roblox.com/docs/production/game-design/design-for-roblox) | Fast/visual FTUE, genre conventions, tourists/locals, social interaction, mobile-oriented visual UI. | Broad design principles still need audience-specific testing. |
| [Roblox — Prototyping](https://create.roblox.com/docs/production/game-design/prototyping) | Paper/Studio prototypes, finding fun, rapid iteration and early technical discovery. | A greybox can produce false positives unless tested on target devices/users. |
| [Roblox — Quest design](https://create.roblox.com/docs/production/game-design/introduction-to-quest-design) | Quests as active learning, discrete tutorial steps, resource drip and progression. | Quests should serve the loop, not become text-heavy detours. |
| [Roblox — UI and UX design](https://create.roblox.com/docs/production/game-design/ui-ux-design) | Prioritization, attention, visual language, conventions, consistency and contextual UI. | No single HUD layout fits every genre. |
| [Roblox — Cross-platform development](https://create.roblox.com/docs/projects/cross-platform) | Input-specific hints, adaptive UI, safe placement and device emulation. | Emulation does not replace physical-device testing. |
| [Roblox — Adaptive design](https://create.roblox.com/docs/production/publishing/adaptive-design) | Input fluidity, responsive layout, dynamic sizing, legibility and user preferences. | Implementation details need testing in Studio. |
| [Roblox — Accessibility](https://create.roblox.com/docs/production/publishing/accessibility) | Text size, contrast, no color-only/sound-only meaning, reduced motion and preferences. | Accessibility is an ongoing test requirement, not a checklist completed once. |
| [Roblox — Add 2D audio](https://create.roblox.com/docs/tutorials/use-case-tutorials/audio/add-2D-audio) | Immediate UI/gameplay feedback and multiple sensory channels. | No universal loudness/mix values; test on real outputs. |

### Official video material

| Source | What was reviewed | Limit recognized |
|---|---|---|
| [Roblox Creators — Recommended for you algorithm Q&A](https://www.youtube.com/watch?v=B3R1ybI3yzs), published 2026-06-18; [official transcript](https://create.roblox.com/docs/videos/recommended-for-you-algorithm-q-a) | Retrieval/ranking explanation; replacement of QPDR with PTR and first-play bounce; Day 1, Days 2–7, Days 8–28 interpretation. | Roblox warns spoken captions/API names can be wrong and says to prefer written docs. |
| [Roblox Creators — How Home Recommendations & Ads Actually Work](https://www.youtube.com/watch?v=tUz_OekIIiU), published 2025-10-30; [official transcript](https://create.roblox.com/docs/videos/how-home-recommendations-ads-actually-work) | Product/Analytics/Ads staff explanations of packaging, personalized recommendations, analytics and acquisition. | Some older terminology is superseded by the 2026 update; current written Discovery docs take precedence. |

### Practitioner material and hit-game context

| Source | What it supported | Limit recognized |
|---|---|---|
| [GamesBeat — Janzen “Jandel” Madsen interview on Grow a Garden](https://gamesbeat.com/janzen-madsen-interview/) | Named developer attributes importance to broad farming fantasy, persistent/offline growth and weekly live service after joining the project. | Self-reported history; does not isolate causality or provide a reusable success formula. |
| [DevForum — How to Successfully Grow Your Game, with Sensei_Developer & Vikinglaw](https://devforum.roblox.com/t/how-to-successfully-grow-your-game-ft-senseideveloper-vikinglaw-promoting-and-advertising-your-game/2535279) | Practitioner discussion of simple/satisfying core gameplay, community, networking and creator outreach. | Published in 2023 and community-authored; any algorithm-specific claims must yield to current official docs. |
| [DevForum — Improving onboarding for a zombie shooter](https://devforum.roblox.com/t/improving-onboarding-for-our-zombie-shooter/3323657) | Developer report that a separate solo tutorial hurt their session/D1 results and contextual in-world teaching was preferable. | Anecdotal and genre-specific; not proof that every separate tutorial fails. |
| [PC Gamer — Grow a Garden reporting](https://www.pcgamer.com/games/survival-crafting/a-roblox-farming-game-made-by-a-teenager-in-like-three-days-had-8-9-million-players-online-at-the-same-time-steam-peaked-at-11-5-million-across-all-games-on-the-same-day/) | Public description of plant/sell/reinvest and offline return loop; contemporaneous scale/context. | Reporting at one point in time; scale numbers are not design KPIs. |
| [IGN — Blox Fruits Dragon Update](https://www.ign.com/articles/blox-fruits-dragon-update-reworks-guns-combat-and-fruits) | Evidence of ongoing combat/content reworks in a long-running action RPG. | Does not prove why Blox Fruits retains users or justify copying its scope. |
| [Official Roblox page — Steal a Brainrot](https://www.roblox.com/games/109983668079237/Steal-a-Brainrot) | The developer's own concise How to Play list: buy, steal from players, generate money, rebirth, and buy troll gear. | A description is not direct gameplay observation or causal evidence of success. |
| [Official Roblox page — Blox Fruits](https://www.roblox.com/games/2753915549/Blox-Fruits) | The developer's description of sword/fruit training, enemy and boss combat, ocean exploration, secrets, and long-term progression. | Current live features and FTUE still require separate observation; the page does not explain retention causation. |

## 4. Engineering sources actually retrieved

| Source | What it supported |
|---|---|
| [Roblox — Securing the client-server boundary](https://create.roblox.com/docs/scripting/security/client-server-boundary) | Validate every client input, rate limit, constrain remotes, validate persistent values and trades. |
| [Roblox — Security and cheat mitigation](https://create.roblox.com/docs/scripting/security/security-tactics) | Server as source of truth for rules, progression and critical decisions. |
| [Roblox — Player data and purchasing](https://create.roblox.com/docs/cloud-services/data-stores/player-data-purchasing) | Session locking, safe save/load behavior, purchase-ID handling and error states. |
| [Roblox — Data store best practices](https://create.roblox.com/docs/cloud-services/data-stores/best-practices) | Server-local profiles, periodic/checkpoint saves, retries/backoff/jitter, ordered key requests and `UpdateAsync`. |
| [Roblox — MicroProfiler](https://create.roblox.com/docs/performance-optimization/microprofiler) | Frame-time consistency, profiling on device and script/server analysis. |
| [Roblox — Improve performance](https://create.roblox.com/docs/performance-optimization/improve) | Replication, humanoid/rendering/load-time optimization and lean initial replicated content. |
| [Roblox — Test on hardware](https://create.roblox.com/docs/performance-optimization/test-on-hardware) | Real-device profiling and extended mobile sessions for thermal throttling. |

## 5. Findings that changed or constrained the playbook

1. **Do not repeat old QPDR-centric advice.** The June 2026 official Q&A explicitly describes a terminology/signal update. Current written Discovery docs are the baseline.
2. **Do not call “30 seconds” an algorithm threshold.** Our first-session timeline is a design target. Official bounce measurement is described in different buckets.
3. **Do not optimize D1 in isolation.** Current RFY guidance looks at immediate behavior and longer play-day/playtime windows, plus social and monetization signals.
4. **Do not treat ads as direct organic ranking.** Sources can assist initial retrieval/audience creation; RFY ranking uses behavior of organically RFY-acquired users.
5. **Do not confuse tutorials with onboarding.** A small visual affordance at the actual point of confusion can outperform adding more explanation.
6. **Do not treat a successful game's feature list as causal evidence.** Hit analysis generates hypotheses; only this game's playtests and cohorts can validate them.
7. **Do not scale content/acquisition before proving the loop.** Roblox's own analytics guidance prioritizes retention and engagement before driving too many new users.
8. **Engineering failures are product failures.** Slow joins, frame spikes, data loss, duplication, broken mobile input, and exploits can all invalidate design work and analytics.

## 6. Remaining research required after a concept is chosen

This general pass does not eliminate concept-specific research. Before production we still need:

- Direct observation of the current closest competitors and their first sessions.
- A defined target audience and actual device/input mix.
- At least several unfamiliar-player greybox tests; findings must be recorded, not invented.
- A real content-production estimate and live-ops capacity assessment.
- A concept-specific IP, safety, age-appropriateness, and monetization review.
- Real published-test analytics and similar-game benchmarks.
- Rechecks of the official Discovery and API documentation at implementation time.

## 7. Pipeline follow-up — connection verified

The original research pass could not find connector assets in this checkout. The user subsequently identified **`ARENA_CONNECT (1).bat`** on `origin/main`. Its decoded PowerShell and Supabase relay protocol were reviewed, and live read-only MCP calls then succeeded against the user's running Windows bridge on 2026-12-01. Studio is in Edit mode with a cloud-persisted place open. No place mutation, script execution, playtest, save, or publish was performed. See [STUDIO_PIPELINE.md](STUDIO_PIPELINE.md) for the verified state and operational details.
