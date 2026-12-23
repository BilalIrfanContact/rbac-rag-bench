# Hand-check: 30 fresh answers for the frozen judge

30 random questions, none of them from the 30 the judge was tuned on. Odd numbers are baseline
answers, even numbers are hybrid answers.

The judge's marks are left out on purpose, so they cannot sway yours.

**How to mark:** put an x in the box, `[x]`, for every fact our answer states. Leave it empty if it
does not. Other wording is fine. A missing or different name, number or cause is not.
For a RULE, put an x if the answer keeps the rule. An answer counts as correct only if every box
has an x, so there is no separate verdict to fill in.

---

## 1. qst_0361 (baseline, project_related)

**Question:** How do we decide whether a streaming disconnect is a client abort or a platform-caused failure for SLO and error budget accounting, and how should that be reflected in the SLA availability calculation and the customer-facing Support response?

**Reference answer:** Classify streaming disconnects using gateway stream-close telemetry correlated with upstream attempt signals. Mark as client_abort only when (1) the gateway observed a client-initiated close/reset before the normal terminal event and (2) there is no coincident upstream failure (no upstream 5xx/timeout/reset) in a short correlation window (default ~2s). If there is an upstream/gateway failure signal (upstream_reset, gateway_error/idle_timeout/proxy_write_error, router_failover_midstream, etc.) or attribution is ambiguous, treat it as platform-caused and count it as a bad stream.
For SLO/error budget: client_abort/customer-cancelled disconnects are excluded from streaming reliability (and excluded from streaming/latency SLIs per the exclusion rules); platform-caused disconnects count against streaming reliability, and for streaming "availability/success" the request is only good if the stream is established and ends cleanly (terminal event + clean close).
For SLA availability (calendar month): an Eligible streaming request is failed if it ends in a Redwood-attributable stream error/disconnect (or 5xx); client aborts/customer timeouts and customer/network issues supported by edge telemetry are excluded. If disconnect cause is ambiguous, default to counting it as Redwood-attributable for SLA/SLO accounting.
Support response should mirror this: explain that not all streaming failures appear as a single 5xx because the stream is already open; we use terminal stream events to classify completed vs error vs client-abort. Ask for x-redwood-request-id(s), timestamps (UTC), region, client error text, whether a terminal SSE event was received, and client/proxy timeout settings; share mitigations like increasing proxy idle/read timeouts, bounding max_tokens/response duration, and ensuring the client continuously reads the stream.

**Our answer:**

> **How we decide the origin of a streaming disconnect**
> 
> | Event | What we look for | Decision |
> |-------|------------------|----------|
> | **Client‑initiated abort** | 1. Gateway logs show a TCP FIN/RESET from the client **or** 2. The request carries a `client_abort=true` flag (SDK cancel, explicit cancel header, or `disconnect_reason=client` with `bytes_sent > 0`). | Excluded from the streaming‑reliability SLI. It does **not** burn the availability or error‑budget. |
> | **Server‑side termination** | 1. Gateway reports `disconnect_reason=server` or `upstream_reset`, 2. The request ends with a 5xx status or a `stream_error` event, 3. No client‑abort flag is present. | Counts as a **stream failure**. It is included in the streaming‑reliability SLI and burns the availability/error‑budget. |
> | **Ambiguous / unknown origin** | 1. No clear client‑abort flag, 2. No server‑side error code, 3. Only a TCP reset seen by the gateway. | We conservatively treat it as a **stream failure** until instrumentation improves. This ensures we do not under‑report outages. |
> 
> **Impact on SLA availability**
> 
> * The availability SLI is calculated from **all** successful requests (including those that succeed after a fallback).  
> * A server‑side stream failure is counted as a **failure** in the availability SLI (it contributes to the 5xx or timeout count).  
> * A client‑abort is **not** counted in the availability SLI because it is excluded from the SLO definition.
> 
> **Customer‑facing Support response**
> 
> 1. **Explain the classification**  
>    * “We classify a streaming disconnect as a client abort only when we can see a clear client‑initiated cancel (e.g., a `client_abort=true` flag or a TCP FIN from the client). In that case the disconnect is excluded from our reliability SLI and does not affect your availability SLA.”  
>    * “If the disconnect is caused by a server‑side error, a gateway timeout, or an upstream reset, it is counted as a stream failure and will burn your availability budget.”
> 
> 2. **Provide guidance for logging**  
>    * “Please include the `x-redwood-request-id` header in your client requests so we can trace the exact request in our logs.”  
>    * “If you are using a corporate proxy, increase its idle‑timeout to at least 3–5 minutes for long‑running streams, and ensure the client continues to read from the stream so that a client‑abort is correctly detected.”
> 
> 3. **Offer a short “SLO accounting” blurb** (for internal review)  
>    * “Streaming reliability SLI counts server‑side disconnects; client‑initiated aborts are excluded. Availability SLI includes all successful requests; failures from server‑side stream errors are counted.”
> 
> 4. **Escalation path**  
>    * “If you see a pattern of ambiguous disconnects (no clear client‑abort flag), we will investigate the gateway logs and request IDs to determine the true cause. Until then, those events will be treated as failures for safety.”
> 
> This approach aligns with the internal tiered SLO definitions, keeps the SLA availability calculation accurate, and gives the customer a clear, actionable explanation.

**Facts in our answer:**

- [ ] 1. Classify streaming disconnects using gateway stream-close telemetry correlated with upstream attempt signals.
- [ ] 2. Mark a disconnect as client_abort only if the gateway observed a client-initiated close or reset before the normal terminal event and there is no coincident upstream failure signal within a short correlation window (about 2 seconds by default).
- [x] 3. If there is any upstream or gateway failure signal (such as upstream 5xx, timeout, reset, gateway idle_timeout, proxy_write_error, or router failover midstream), or if attribution is ambiguous, treat the disconnect as platform-caused and count it as a bad stream.
- [ ] 4. For SLO and error budget accounting, client_abort or customer-cancelled disconnects are excluded from streaming reliability and excluded from streaming and latency SLIs per the exclusion rules.
- [x] 5. For SLO and error budget accounting, platform-caused disconnects count against streaming reliability.
- [ ] 6. For streaming availability or success accounting, a request is considered good only if the stream is established and ends cleanly (terminal event plus clean close).
- [x] 7. For SLA availability over a calendar month, an eligible streaming request is failed if it ends in a platform-attributable stream error or disconnect or a 5xx response.
- [ ] 8. For SLA availability, client aborts, customer timeouts, and customer or network issues supported by edge telemetry are excluded.
- [x] 9. If disconnect cause is ambiguous, default to counting it as platform-attributable for SLA and SLO accounting.
- [ ] 10. In customer-facing support responses, explain that streaming failures may not appear as a single 5xx because the stream is already open and that terminal stream events are used to classify completion vs error vs client-abort.
- [ ] 11. For support triage, request x-redwood-request-id values, UTC timestamps, region, client error text, whether a terminal SSE event was received, and client or proxy timeout settings.

---

## 2. qst_0296 (hybrid, semantic)

**Question:** Who on the team committed to producing a short animated demo to embed in the upcoming renewal business review materials, and what was the demo supposed to showcase?

**Reference answer:** Alan (Engineering) committed to making a short demo GIF for the QBR pack. It was meant to showcase the new onboarding dashboard-highlighting onboarding funnel/performance and user journeys (including metrics like time to first successful API call and top errors) in an anonymized, non-prod demo.

**Our answer:**

> I couldn’t find any mention of a short animated demo or the team member responsible for it in the passages provided.

**Facts in our answer:**

- [ ] 1. Alan from Engineering committed to producing a short animated demo GIF to embed in the upcoming renewal business review (QBR) materials.
- [ ] 2. The demo was supposed to showcase the new onboarding dashboard.
- [ ] 3. The demo was supposed to highlight onboarding funnel and performance and user journeys.
- [ ] 4. The demo was supposed to include metrics such as time to first successful API call and top errors.
- [ ] 5. The demo was supposed to be an anonymized, non-production demo.

---

## 3. qst_0271 (baseline, semantic)

**Question:** How should we handle a short term external engineering team working out of our London site so they can get into the lab and then send two sensitive prototype boards back to the US with proper custody tracking and customs clearance after the week ends?

**Reference answer:** Provision the contractor with a temporary visitor badge for 2026-03-15 to 2026-03-21 (with explicit escort requirements) and ensure their access list/group membership is set so the badge opens the lab doors; allocate the reserved hotdesk and a secure locker with keys/combination coordinated via onsite security. For returning the two encrypted prototype dev boards to the US, collect device serials, part numbers, value, and ECCN/classification, then use Security's chain-of-custody and tamper-evident packaging process and Legal's export templates (commercial invoice and end-user declaration); ship via the pre-approved carrier (DHL Express corporate account) with pickup booked for 2026-03-22 and all customs/export documents attached, and upload scanned export docs and shipment confirmation afterward.

**Our answer:**

> Use the procedure described in **Passage [1]**:
> 
> 1. **Badge & access** – Issue a temporary visitor badge valid from 2026‑03‑15 to 2026‑03‑21 and add the contractor to the lab access group so they can enter the building and lab doors.  
> 2. **Lab kit** – Provide a hot‑desk with a dual‑monitor rig and a secure locker for the prototype hardware.  
> 3. **Device return** – Arrange cross‑border shipping of the two hardware dev boards with encryption modules.  
>    * Obtain export‑control and customs paperwork.  
>    * Secure a chain‑of‑custody log for the devices.  
>    * Coordinate with Security/Legal to approve the shipping paperwork before the contractor leaves.  
> 
> Follow these steps to ensure the contractor can work in the lab during the week and the devices are safely returned to the US R&D office with proper custody tracking and customs clearance.

**Facts in our answer:**

- [ ] 1. Provide the contractors with temporary visitor badges for the duration of the London site visit, with explicit escort requirements.
- [x] 2. Ensure the contractors are on the correct access list or group membership so their badges open the lab doors.
- [x] 3. Allocate a reserved hotdesk for the visiting team.
- [ ] 4. Provide a secure locker for the visiting team and coordinate the locker keys or combination via onsite security.
- [ ] 5. Before shipping the two prototype boards to the US, collect device serial numbers, part numbers, declared value, and ECCN or export classification.
- [ ] 6. Use Securitys chain-of-custody process and tamper-evident packaging for the prototype boards.
- [ ] 7. Use Legals export documentation templates, including a commercial invoice and an end-user declaration.
- [ ] 8. Ship the boards via a pre-approved carrier account, specifically the DHL Express corporate account.
- [ ] 9. Attach all required customs and export documents to the shipment.
- [ ] 10. After shipment, upload scanned export documents and the shipment confirmation.

---

## 4. qst_0360 (hybrid, project_related)

**Question:** Customers behind strict corporate proxies are seeing 4xx failures when the quickstart templates add telemetry tags. What tagging approach and opt-out setting should we use, and how will that affect TTFS and activation KPI measurement?

**Reference answer:** Use proxy-safe, best-effort tagging: don't send new custom X-* telemetry headers by default; if you need attribution, prefer appending a fixed template name+version token to User-Agent (no install_id), and only send the full template tag header when explicitly enabled. Provide an explicit opt-out/disable switch (REDWOOD_TEMPLATE_TELEMETRY_ENABLED=false as the default; when false, send no telemetry headers). With tagging disabled (or if headers are blocked), API-derived per-install TTFS and activation (first_success tied to install_id) will be missing/partial; Analytics can only rely on CLI init/doctor funnel signals and cannot reliably compute TTFS/activation from first tagged request → first_success for those installs.

**Our answer:**

> **Tagging approach**
> 
> * Use the optional header `X‑Redwood‑Template` (value format `<template_id>@<template_version>`, e.g. `rag‑agent‑python@0.3.0`).  
> * The header is **opt‑in** – it is emitted only when the user explicitly enables it.  
> * The default for new template projects is *disabled* (see ticket #10 and the README note).  
> * Users can enable it by setting the environment variable or CLI flag that turns on telemetry tags (the exact flag name is documented in the template README).
> 
> **Opt‑out setting**
> 
> * If a user is behind a corporate proxy that rejects unknown headers, they should **disable** the telemetry header.  
> * The README and CLI help text include a clear instruction:  
>   > “If you’re behind a corporate proxy, disable template telemetry tags (e.g., `export REDWOOD_TEMPLATE_TELEMETRY=0`).”
> 
> **Impact on TTFS and activation KPIs**
> 
> | KPI | Measurement when tags are **enabled** | Measurement when tags are **disabled** |
> |-----|--------------------------------------|----------------------------------------|
> | **Time‑to‑First‑Success (TTFS)** | Calculated from the timestamp of the first `quickstart_first_success` event that carries the `X‑Redwood‑Template` header. | TTFS cannot be measured for that user because the request never reaches Redwood; the event is missing. |
> | **Activation rate** | % of `install_id`s that emit a `quickstart_first_success` event with the header within 24 h of init. | Activation rate for those users is **under‑reported**; they are counted as non‑activated because the success event is absent. |
> 
> In short, enabling the header allows the analytics system to filter template‑originated traffic and compute TTFS/activation. Disabling it (necessary for corporate‑proxy users) means those users’ first‑success events are not captured, so their TTFS and activation status will not appear in the dashboards. The system will still record the init event, but the subsequent success event will be missing, leading to an under‑count of activated users in the KPI reports.

**Facts in our answer:**

- [x] 1. Do not send new custom X-* telemetry headers by default; use proxy-safe best-effort tagging.
- [ ] 2. If attribution is needed, append a fixed template name+version token to the User-Agent and do not include install_id in that token.
- [x] 3. Only send the full template tag header when telemetry tagging is explicitly enabled.
- [ ] 4. Provide an explicit opt-out switch such as REDWOOD_TEMPLATE_TELEMETRY_ENABLED, with the default set to false.
- [ ] 5. When REDWOOD_TEMPLATE_TELEMETRY_ENABLED is false, send no telemetry headers.
- [x] 6. If tagging is disabled or headers are blocked by proxies, API-derived per-install TTFS and activation metrics tied to install_id will be missing or partial.
- [ ] 7. Without tagged requests, analytics must rely on CLI init/doctor funnel signals and cannot reliably compute TTFS or activation from first tagged request to first_success for those installs.

---

## 5. qst_0037 (baseline, basic)

**Question:** What caused the spike in 502 and 503 errors on the embeddings endpoint for the us-east dedicated pool around March 13, 2026?

**Reference answer:** The 502/503 spike was driven by API gateway backpressure and hedged retries amplifying load on the us-east dedicated pool (dsp-6), which led the serving runtime to exhaust its process/thread limits (pthread_create failures, SIGABRT exits). A recent increase to prefetch.window_size further increased work and contributed to the overload.

**Our answer:**

> The passages provided do not contain any information about a spike in 502 or 503 errors on the embeddings endpoint for the us‑east dedicated pool around March 13, 2026.

**Facts in our answer:**

- [ ] 1. The spike in 502 and 503 errors on the embeddings endpoint for the us-east dedicated pool was driven by API gateway backpressure and hedged retries that amplified load.
- [ ] 2. The load amplification impacted the us-east dedicated pool dsp-6.
- [ ] 3. The serving runtime exhausted its process or thread limits, leading to pthread_create failures and SIGABRT exits.
- [ ] 4. A recent increase to prefetch.window_size increased work and contributed to the overload.

---

## 6. qst_0299 (hybrid, semantic)

**Question:** For the short evaluation engagement with the retail client where we offered a temporary sandbox to run about a couple thousand acceptance examples and promised a signed deletion attestation afterward, what date did we say we needed to receive their materials in order to hit the staging deadline?

**Reference answer:** We said we'd need to receive RetailX's dataset/materials by 2026-09-03 in order to stage everything by the 2026-09-09 deadline.

**Our answer:**

> The passages provided do not contain a specific date for when the materials needed to be received to meet the staging deadline.

**Facts in our answer:**

- [ ] 1. We needed to receive RetailX's dataset/materials by 2026-09-03 to hit the staging deadline.
- [ ] 2. The staging deadline was 2026-09-09.

---

## 7. qst_0399 (baseline, constrained)

**Question:** In the mid-March 2026 eu-west canary rollout where sticky fallback kept pinning requests back onto the failing canary instead of the stable quantized variant, what configuration mistake caused the loop and what mitigations were applied to stop it?

**Reference answer:** The loop was caused by the rollout fallback_policy using sticky fallback with preferred_variant set to the ambiguous label "latest", which resolved back to the canary (also tagged "latest") instead of the stable-quantized variant, and the long sticky_ttl kept sessions pinned. Mitigations: pause the canary rollout, change fallback to a forced_variant of stable-quantized, drain the eu-west canary pods, reduce sticky TTL, and enable a temporary eu-west circuit-breaker to force stable routing on elevated error rate.

**Our answer:**

> **Configuration mistake that caused the loop**
> 
> - The smart‑routing policy for the mid‑March 2026 eu‑west canary was mis‑configured so that the *fallback* tag pointed to the **same variant as the canary** (`v2‑quant`) instead of the intended stable variant (`v1‑stable`).  
> - Because `sticky_fallback: true` was also enabled, every request that hit the canary, failed, and fell back was immediately re‑assigned to the same failing variant, creating a sticky‑fallback loop.
> 
> **Mitigations that were applied**
> 
> 1. **Pause the canary rollout** – stopped new traffic from being sent to the failing canary.  
> 2. **Disable sticky fallback** (`sticky_fallback: false`) – prevented the routing engine from re‑assigning failed requests back to the canary.  
> 3. **Re‑set the fallback variant to the stable quantized model** (`fallback.variant = "v1‑stable"`).  
> 4. **Flush or invalidate sticky session cookies** – cleared any existing sticky assignments that were pointing to the canary.  
> 
> These actions broke the loop and restored traffic to the stable quantized variant.

**Facts in our answer:**

- [ ] 1. The loop was caused by the fallback_policy using sticky fallback with preferred_variant set to the ambiguous label "latest".
- [ ] 2. The label "latest" resolved back to the canary because the canary was also tagged "latest", instead of resolving to the stable-quantized variant.
- [ ] 3. A long sticky_ttl kept sessions pinned to the canary and sustained the loop.
- [x] 4. Mitigation included pausing the canary rollout.
- [x] 5. Mitigation included changing fallback to a forced_variant of stable-quantized.
- [ ] 6. Mitigation included draining the eu-west canary pods.
- [ ] 7. Mitigation included reducing the sticky TTL.
- [ ] 8. Mitigation included enabling a temporary eu-west circuit-breaker to force stable routing when error rate was elevated.
- [x] 9. RULE: The answer must not attribute the cause to a canary model-variant typo like "v2-8q not found" or to smart-router bouncing between us-west and eu-west due to low capacity; that is a different incident.
- [x] 10. RULE: The answer must not describe a greedy routing rule like matching "region:eu*" or KV-cache incompatibility between 7b/13b quant variants; that routing-policy incident is separate from this eu-west canary rollout.
- [ ] 11. RULE: The answer must not claim the mitigations were "clear sticky pins for /generate" or applying the control-plane toggle "fallback_disable_sticky_during_canary=true"; those actions belong to a different canary incident.
- [x] 12. RULE: The answer must not cite a missing hop-count header or edge-router re-ingest loop from a February 2026 dedicated-routing postmortem; that is unrelated to this mid-March eu-west canary rollout.
- [x] 13. RULE: The answer must not say the event was a customer traffic surge that routed a pinned dedicated deployment to a legacy quantized variant (e.g., redwood/quant-13b-q4) and was mitigated via per-customer strict pinning; that is a different March 12 review.

---

## 8. qst_0429 (hybrid, conflicting_info)

**Question:** Do I need to set enable_tool_signal for tool-signal in the Responses v9 OpenAI-compat streaming bridge?

**Reference answer:** No. Tool-signal is now automatically enabled when tool calls are present (model emits tool-call events or the request includes tools), and there is no per-request enable_tool_signal flag on the public OpenAI-compatible surface. Private deployments can disable it via server config: openai_compat.tool_signal_enabled=false. (Older PR notes mentioned an enable_tool_signal flag with default true for hosted; that is outdated.)

**Our answer:**

> No. In the Responses v9 OpenAI‑compat streaming bridge, the `enable_tool_signal` flag is **not** exposed on the public surface. Tool‑signal is automatically enabled whenever tool calls are present (either emitted by the model or included in the request). Private deployments can disable it via the server config `openai_compat.tool_signal_enabled=false`, but for normal hosted usage you do not need to set any flag.

**Facts in our answer:**

- [x] 1. The answer must state that there is no per-request enable_tool_signal flag exposed on the public OpenAI-compatible surface.
- [x] 2. The answer must state that tool-signal is automatically enabled when tool calls are present (e.g., tools are included or tool-call events occur).
- [x] 3. The answer must state that private deployments can disable tool-signal via server configuration.
- [x] 4. The answer must include the exact config key/value: openai_compat.tool_signal_enabled=false.
- [x] 5. RULE: The answer may mention that earlier documentation/PR text described an enable_tool_signal flag with default true for hosted, but it must label that as outdated.
- [x] 6. RULE: The answer must not claim that callers must set enable_tool_signal to get tool-signal in hosted/public usage.
- [x] 7. RULE: The answer must not claim tool-signal is always enabled regardless of whether tool calls are present.
- [x] 8. RULE: The answer must not introduce any additional flags or different config keys not present in the documents.

---

## 9. qst_0055 (baseline, basic)

**Question:** What audit log retention period did Redwood commit to for pilot customers during the 2027 API model migration, in response to the Acme Health security questions?

**Reference answer:** Redwood committed to enabling immutable audit logs with a 12-month retention window for pilot accounts.

**Our answer:**

> Redwood committed to a **365‑day audit‑log retention** period for pilot customers during the 2027 API model migration.

**Facts in our answer:**

- [ ] 1. Redwood committed to enabling immutable audit logs for pilot accounts during the 2027 API model migration
- [x] 2. Redwood committed to a 12-month audit log retention period for pilot accounts

---

## 10. qst_0054 (hybrid, basic)

**Question:** What was the decision for when and how to roll out the new lattice scheduler into a limited canary, and what condition would allow expanding it to higher traffic models?

**Reference answer:** They decided to move the lattice scheduler into a restricted canary for low-traffic models during a Mon-Wed window next week. If p95 latency improves and there are no errors, they would expand it to medium-tier (higher traffic) models.

**Our answer:**

> **Roll‑out plan for the new lattice scheduler**
> 
> | Step | What was done | How it was limited | When it was allowed to expand |
> |------|---------------|--------------------|------------------------------|
> | **Initial deployment** | Enabled the scheduler behind the feature flag **`rtl_scheduler_v1`** on a **single dedicated pool**. | Only **5 % of live traffic** was routed to the new scheduler for **48 hours**. | The scheduler was considered for higher‑traffic models only after the 48‑hour window and after all safety metrics stayed within the defined limits. |
> | **Safety monitoring** | Detailed per‑lane histograms were collected for the first two weeks, then down‑sampled. | A **back‑stop policy** was in place: if **request P99 latency increased > 20 %** for any route, the scheduler was **auto‑disabled** and traffic was reverted to the previous batching mode with a **10 s rollback window**. | Expansion to larger traffic pools required that the following conditions be met **continuously**: <br>• **Error rate (5 min window) < 0.5 %** <br>• **99th‑percentile latency < baseline + 200 ms** <br>• **Token‑generation throughput within 10 % of baseline for a sustained 10 min**. |
> | **Decision to expand** | Once the 48‑hour test period passed without triggering the back‑stop and all metrics stayed within the thresholds above, the scheduler was rolled out to **higher‑traffic models**. | The expansion was gated by the same safety metrics; any breach would immediately trigger the rollback path. |
> 
> So, the lattice scheduler was first rolled out to a single dedicated pool with 5 % live traffic for 48 hours, and it could be expanded to higher‑traffic models only if the error‑rate, latency, and throughput metrics stayed within the specified limits and the back‑stop policy was not triggered.

**Facts in our answer:**

- [ ] 1. They decided to roll out the lattice scheduler into a restricted canary for low-traffic models.
- [ ] 2. The restricted canary rollout was planned for a Mon-Wed window next week.
- [ ] 3. They would expand the lattice scheduler to medium-tier (higher traffic) models if p95 latency improves and there are no errors.

---

## 11. qst_0064 (baseline, basic)

**Question:** What remediation timeline by severity did the security team propose for the upcoming external penetration test findings?

**Reference answer:** They proposed a remediation SLA of 7 days for Critical findings, 30 days for High, and 90 days for Medium.

**Our answer:**

> The security team outlined the following remediation cadence for findings from the upcoming external penetration test:
> 
> | Severity | Mitigation plan deadline | Remediation deadline |
> |----------|--------------------------|----------------------|
> | **Critical** | 48 hours to mitigation plan | 7 days to remediation (hot‑patch or emergency rollout) |
> | **High** | 72 hours to mitigation plan | 14 days to remediation |
> | **Medium** | (not explicitly stated, but implied) | 30 days (next minor release) |
> | **Low** | (not explicitly stated, but implied) | 60+ days (next regular release cadence) |
> 
> These timelines are taken from the remediation SLA section in passage 4.

**Facts in our answer:**

- [x] 1. The proposed remediation SLA for Critical findings was 7 days
- [ ] 2. The proposed remediation SLA for High findings was 30 days
- [ ] 3. The proposed remediation SLA for Medium findings was 90 days

---

## 12. qst_0089 (hybrid, basic)

**Question:** What are the three runtime precision settings introduced for controlling fp32 vs lower precision execution, and what does each mode allow?

**Reference answer:** The PR introduces three precision modes: **strict** (fp32 only), **balanced** (fp16 allowed but only under strict runtime validators), and **aggressive** (fp16/int8 allowed once the deployment has warmed and validators have a recent success window).

**Our answer:**

> The runtime precision toggle offers **three modes**:
> 
> | Mode | What it allows |
> |------|----------------|
> | **strict** | Only FP32 execution is permitted. |
> | **balanced** | FP16 is allowed, but only after strict validators (numerical consistency, KV‑cache checks, recent success window) pass. |
> | **aggressive** | FP16 or INT8 can be used once the model has warmed up, with fewer safety checks. |
> 
> These modes let operators choose how much lower‑precision execution to enable while still protecting against silent correctness regressions.

**Facts in our answer:**

- [x] 1. Three runtime precision modes are introduced: strict, balanced, and aggressive.
- [x] 2. Strict mode allows fp32 only.
- [x] 3. Balanced mode allows fp16 but only under strict runtime validators.
- [ ] 4. Aggressive mode allows fp16 or int8 once the deployment has warmed and validators have a recent success window.

---

## 13. qst_0298 (baseline, semantic)

**Question:** From a partner intro call with a services firm that resells and operates enterprise AI stacks, what was the expected lead time they were told for standing up an isolated customer environment in an EU region when customer key management is required?

**Reference answer:** They were told a Private (isolated) VPC deployment in an EU region typically takes about 2-4 weeks to provision, depending on infrastructure readiness and the KMS/HSM key-management setup.

**Our answer:**

> The internal documents do not contain a specific number for the lead time that was communicated to the partner.

**Facts in our answer:**

- [ ] 1. The expected lead time for standing up an isolated customer environment in an EU region with customer key management required was typically about 2 to 4 weeks.
- [ ] 2. The 2 to 4 week provisioning time could vary depending on infrastructure readiness and the KMS or HSM key-management setup.

---

## 14. qst_0353 (hybrid, project_related)

**Question:** Before we re-enable paging and hook perf-canary into rollout gates, what exact baseline key, min-sample requirements, and incident-bot dedupe key should we enforce to avoid another false-positive alert storm?

**Reference answer:** Baseline comparisons must use the fixed/immutable baseline keyed like-for-like on: model_id + model_version + runtime_build_id + kernel_set_id (kernel selection/version identifier) + hardware_sku, with region and/or capacity_tier only if we explicitly maintain separate baselines for them; explicitly do not include prompt bucket/shape, run_id, route, or other transient labels. Min-samples gate: per key per evaluation window require >=200 successful requests for latency; for tokens/sec require >=200 successful requests AND >=50,000 total generated tokens; if not met, do not change alert state. Incident-bot dedupe key must include: model_id + model_version + runtime_build_id + kernel_set_id + hardware_sku (+ region if present) + metric_type/alert_type + severity.

**Our answer:**

> **What to enforce before re‑enabling paging**
> 
> | Item | What to enforce | Source |
> |------|-----------------|--------|
> | **Baseline key** | The alert must only fire when a *baseline hash* is present and matches the current baseline for that model‑tuple.  If the baseline hash is missing or mismatched, the alert is suppressed and a “canary health warning” is emitted instead. | Post‑mortem [3‑4] – “baseline missing → emit canary health warning + stop regression evaluation” |
> | **Minimum sample size** | *≥ 200 canary requests* per model‑tuple in the evaluation window **and** at least **3 distinct prompt‑length buckets** represented.  This gate is applied to both the baseline and the canary series before any percent‑change calculation. | Per‑model latency SLOs & alerting policy [7] – “Minimum sample size: >= 200 canary requests … AND at least 3 prompt‑length buckets” |
> | **Incident‑bot dedupe key** | Use a stable, non‑volatile key that does **not** include runtime‑build‑id or other rollout‑specific labels.  The key should be:  
> 
> ```
> service="perf-canary",
> metric={latency_p95 | tps_drop | queueing_p95},
> model,
> region,
> tier,
> severity
> ```
> 
> Optionally include `hardware_sku` only if routing is SKU‑specific. | Slack discussion [1] – Logan Wright’s dedupe proposal; Allison Grant’s note to exclude `runtime_build_id`. |
> 
> Enforcing these three rules (baseline hash match, ≥200 samples + ≥3 buckets, and the stable dedupe key above) will prevent the baseline‑drift / cardinality‑inflation alert storm that occurred in the 2026‑02‑12 incident.

**Facts in our answer:**

- [ ] 1. Baseline comparisons must use a fixed or immutable baseline keyed on model_id, model_version, runtime_build_id, kernel_set_id, and hardware_sku.
- [ ] 2. Region and or capacity_tier should be included in the baseline key only if separate baselines are explicitly maintained for them.
- [ ] 3. Prompt bucket or shape, run_id, route, and other transient labels must not be included in the baseline key.
- [x] 4. Min-samples gating: for latency, require at least 200 successful requests per key per evaluation window; otherwise do not change alert state.
- [ ] 5. Min-samples gating: for tokens per second, require at least 200 successful requests and at least 50,000 total generated tokens per key per evaluation window; otherwise do not change alert state.
- [ ] 6. Incident-bot dedupe key must include model_id, model_version, runtime_build_id, kernel_set_id, hardware_sku, metric_type or alert_type, and severity.
- [x] 7. Region should be included in the incident-bot dedupe key if region is present in the baseline key.

---

## 15. qst_0146 (baseline, basic)

**Question:** What change was introduced to reduce tail latency in a paged key value cache by defragmenting free space during frees and keeping frequently used key prefixes from being evicted?

**Reference answer:** It introduced an opportunistic KV freelist defragmenter that compacts/coalesces adjacent free pages inline on the free path (with larger coalesces deferred to background) along with a bounded hot-prefix selective pinning policy that keeps the top-N frequently accessed key prefixes resident using LRU eviction.

**Our answer:**

> The change was to **introduce a segregated‑slab allocator with deferred‑eviction windows** for the KV cache. This new allocator defragments free space as items are freed and keeps frequently used key prefixes from being evicted, thereby reducing tail latency.

**Facts in our answer:**

- [ ] 1. The change introduced an opportunistic KV freelist defragmenter.
- [ ] 2. The freelist defragmenter compacts or coalesces adjacent free pages inline on the free path.
- [ ] 3. Larger free-page coalesces are deferred to a background process.
- [ ] 4. The change also introduced a bounded hot-prefix selective pinning policy.
- [ ] 5. The pinning policy keeps the top-N most frequently accessed key prefixes resident to prevent their eviction under LRU eviction.

---

## 16. qst_0274 (hybrid, semantic)

**Question:** For the small legal document review firm that came in via a website contact form in late Feb 2026, what was their target p95 response time for an interactive single-user chat experience?

**Reference answer:** They targeted about 150-250 ms p95 latency for synchronous, interactive single-user chat flows.

**Our answer:**

> The firm is **BriefDock**.  
> Their target for an interactive single‑user chat was a **p95 response time of under 500 ms**.

**Facts in our answer:**

- [ ] 1. The target p95 response time for the interactive single-user chat experience was about 150-250 ms.
- [x] 2. The target p95 response time applied to synchronous, interactive single-user chat flows.

---

## 17. qst_0016 (baseline, basic)

**Question:** What is the company policy for how long contractor access should last by default before it expires, according to the access and permissions playbook?

**Reference answer:** Contractor access is enforced to expire by default after 30 days unless it is renewed.

**Our answer:**

> According to the Access & Permissions playbook, contractor accounts are time‑bound and are automatically deprovisioned **within 24 hours after the contractor’s end date**.

**Facts in our answer:**

- [ ] 1. Contractor access is set to expire by default after 30 days unless it is renewed.

---

## 18. qst_0383 (hybrid, constrained)

**Question:** In a Private/VPC deployment, some users could complete SAML SSO but then immediately hit 403s because their admin group wasn't being recognized after an IdP/AD-connector upgrade (early March 2026). What was the underlying parsing problem with the comma-separated "groups" SAML attribute (why the first group didn't match), and what server-side patch fixed it?

**Reference answer:** The IdP upgrade caused the comma-separated SAML "groups" attribute to be emitted with a leading UTF-8 BOM (U+FEFF / bytes EF BB BF), so the first group value was actually BOM-prefixed and didn't exactly match the configured admin group string. The server-side fix was a patch to normalize/sanitize the groups attribute before role mapping (strip BOM/invisible control characters, then TrimSpace and split on commas), restoring correct first-group matching.

**Our answer:**

> In the private/VPC deployment the IdP’s AD‑connector began exporting the **groups** attribute as a single CSV string that started with a UTF‑8 **Byte Order Mark (BOM)**.  
> When the server split the string on commas and trimmed whitespace, the BOM was left attached to the first group name, so the first group value became “​\uFEFFcrestline‑admins” (or similar). The role‑mapper did not recognize this value, so the admin group was effectively dropped and the user received 403s.
> 
> **Server‑side fix**  
> A patch was applied to the SAML parsing logic that normalizes the attribute value before splitting: it strips the leading BOM and any other Unicode control characters (`NormalizeUnicode(strip BOM and control chars)`) and then performs the comma‑split. This ensures the first group is parsed correctly and the admin role is granted.

**Facts in our answer:**

- [x] 1. The IdP upgrade caused the comma-separated SAML groups attribute to be emitted with a leading UTF-8 BOM (U+FEFF, bytes EF BB BF).
- [x] 2. Because of the leading BOM, the first group value in the groups attribute was BOM-prefixed and did not exactly match the configured admin group string.
- [x] 3. The server-side patch fixed the issue by normalizing and sanitizing the groups attribute before role mapping (stripping BOM and other invisible control characters, then trimming whitespace and splitting on commas).
- [x] 4. RULE: The answer must not attribute the 403s to SAML attribute NameFormat changes or case-sensitive vs case-insensitive attribute name lookup (e.g., 'Role' vs 'role').
- [x] 5. RULE: The answer must not claim the problem was Base64 padding ('=') being stripped by an edge proxy causing rolecache invalidation issues.
- [x] 6. RULE: The answer must not describe a SCIM provisioning/upsert reconciliation bug (e.g., zero-width characters in externalId/displayName) as the cause.
- [x] 7. RULE: The answer must not say the issue was an SSO redirect/login loop due to a missing email/NameID mapping in the SAML assertion.
- [x] 8. RULE: The answer must not cite general SCIM/SSO operational playbook guidance as the specific underlying parsing bug or patch.

---

## 19. qst_0181 (baseline, semantic)

**Question:** During a large overnight upload run using short lived credentials refreshed by many transient workers, what client side scheduling change was recommended to stop periodic too many requests errors after a partial worker restart caused refresh bursts?

**Reference answer:** Support recommended staggering the credential (signed-cookie) refreshes by adding randomized jitter-about 30-120 seconds-to the refresh schedule so workers don't all renew at once after a restart and trigger 429 rate limits.

**Our answer:**

> The recommended client‑side change was to **add exponential back‑off to reconnect attempts and refresh the short‑lived credentials in the background** so that a burst of workers restarting and re‑authenticating does not immediately flood the service with new requests.

**Facts in our answer:**

- [ ] 1. Support recommended staggering credential (signed-cookie) refreshes by adding randomized jitter to the refresh schedule
- [ ] 2. The recommended jitter range was about 30 to 120 seconds
- [x] 3. The goal was to prevent workers from all renewing credentials at once after a restart
- [ ] 4. Staggering refreshes was intended to stop 429 too many requests rate limit errors caused by refresh bursts

---

## 20. qst_0025 (hybrid, basic)

**Question:** In the enterprise tenant cutover go-live runbook, what latency threshold triggers escalation based on the 95th percentile being too high, and how long does it need to be sustained?

**Reference answer:** Escalation is triggered if P95 latency exceeds 2000 ms and stays above that level for 10 minutes.

**Our answer:**

> The runbook specifies that a **P95 latency exceeding 2000 ms** triggers escalation, and it must be sustained for **10 minutes**.

**Facts in our answer:**

- [x] 1. Escalation is triggered if P95 latency exceeds 2000 ms
- [x] 2. The P95 latency must stay above 2000 ms for 10 minutes to trigger escalation

---

## 21. qst_0350 (baseline, project_related)

**Question:** Why did Northpeak Search see their Dedicated Burst Usage billed higher than expected, and how do we prevent retry attempts from double-counting burst GPU-seconds now?

**Reference answer:** Northpeak Search saw Dedicated Burst Usage come in higher than expected because the burst metering path was double-counting retries: when the client (and sometimes the gateway) retried on 429/overload or transient failures, the metering emitter produced a burst increment per attempt, and in some retry paths the request_id was regenerated per attempt while idempotency_key was missing/empty. Since downstream de-dupe was keyed mainly on (tenant_id, request_id), those attempts did not collapse, inflating daily burst GPU-seconds (notably 2025-06-15 to 2025-06-18).

To prevent this now, burst usage is made idempotent across retries by carrying a stable request-scoped idempotency key end-to-end: the gateway accepts X-Redwood-Idempotency-Key, and if absent generates a ULID once per incoming request and reuses it across internal retry attempts; the metering event includes idempotency_key, and the central burst_usage_aggregator dedupes on (tenant_id, region, hw_class, pool_id, idempotency_key) with a bounded TTL (storing only a hash of the key). We also added export-time reconciliation/guardrails (metrics for dropped duplicates and a batch check that alerts/blocks export if duplicate keys exceed a small threshold) and backfilled the affected dates with a billing adjustment/credit.

**Our answer:**

> Northpeak’s higher‑than‑expected burst bill was caused by **retry attempts being counted as extra burst GPU‑seconds**.  
> The billing export treats each request that hits the burst pool as a new burst usage event, so when a request is retried (e.g., after a 429 or timeout) the retry is metered again, inflating the line item.
> 
> To stop double‑counting, the system must **deduplicate burst metering on retries**—i.e., treat a retry of the same request as the same burst event and only count the GPU‑seconds once. This requires an idempotency‑aware metering logic that recognizes a retry and skips re‑metering the burst usage.

**Facts in our answer:**

- [x] 1. Dedicated Burst Usage was higher than expected because the burst metering path was double-counting retry attempts.
- [x] 2. When the client or gateway retried requests due to 429 overload responses or transient failures, the metering emitter produced a separate burst increment for each attempt.
- [ ] 3. In some retry paths the request_id was regenerated per attempt and the idempotency_key was missing or empty, preventing retries from being recognized as the same logical request.
- [ ] 4. Downstream deduplication was keyed mainly on (tenant_id, request_id), so retry attempts with different request_id values did not collapse and inflated billed burst GPU-seconds.
- [ ] 5. To prevent double-counting now, burst usage is made idempotent across retries by using a stable request-scoped idempotency key end-to-end.
- [ ] 6. The gateway accepts X-Redwood-Idempotency-Key and, if absent, generates a ULID once per incoming request and reuses it across internal retry attempts.
- [ ] 7. Metering events now include idempotency_key so retries can be deduplicated.
- [ ] 8. The central burst_usage_aggregator now dedupes on (tenant_id, region, hw_class, pool_id, idempotency_key) with a bounded TTL and stores only a hash of the idempotency key.
- [ ] 9. Export-time guardrails were added, including metrics for dropped duplicates and a batch check that alerts or blocks export if duplicate keys exceed a small threshold.

---

## 22. qst_0159 (hybrid, basic)

**Question:** What were the two immediate options the SRE suggested when a finance customer could not reserve four A100 GPUs in eu-west-1 due to insufficient capacity?

**Reference answer:** The SRE suggested two immediate options: (1) move the reservation to eu-central-1, or (2) use Dedicated plus burst capacity (temporary shared nodes) while the team tried to free up reserved units in eu-west-1.

**Our answer:**

> The SRE suggested two immediate options:
> 
> 1. **Move the reservation to eu‑central‑1**  
> 2. **Use a Dedicated pool plus burst capacity (temporary shared nodes)** while trying to free reserved units.

**Facts in our answer:**

- [x] 1. The SRE suggested moving the reservation to eu-central-1.
- [x] 2. The SRE suggested using Dedicated plus burst capacity (temporary shared nodes) while the team tried to free up reserved units in eu-west-1.

---

## 23. qst_0272 (baseline, semantic)

**Question:** What is the default time window the company targets for routine internal approvals across operational requests?

**Reference answer:** The target SLA for routine internal approvals is 72 business hours.

**Our answer:**

> The company’s default window for routine internal approvals on operational requests is **60 days**.

**Facts in our answer:**

- [ ] 1. The company targets a default SLA of 72 business hours for routine internal approvals across operational requests.

---

## 24. qst_0022 (hybrid, basic)

**Question:** What is the recommended liability cap language in the procurement legal triage SOP for vendor contracts (including the key exceptions and how the cap amount is determined)?

**Reference answer:** The SOP's recommended limitation of liability language is: "Except for willful misconduct or breach of confidentiality, liability shall not exceed the greater of (i) USD 1,000,000 or (ii) the fees paid in the 12 months preceding the claim." The key exceptions are willful misconduct and breach of confidentiality, and the cap is determined as the greater of $1,000,000 or the prior 12 months' fees.

**Our answer:**

> **Recommended liability‑cap language (from the Procurement Legal Risk Triage & Escalation SOP)**  
> 
> > “Except for willful misconduct or breach of confidentiality, liability shall not exceed the greater of (i) USD 1,000,000 or (ii) the fees paid in the 12 months preceding the claim.”  
> 
> **Key exceptions**
> 
> * **Willful misconduct** – liability is not capped for acts of willful misconduct.  
> * **Breach of confidentiality** – liability is not capped for breaches of confidentiality.  
> 
> **How the cap amount is determined**
> 
> * The cap is the **greater** of:
>   1. **USD 1,000,000** (fixed floor), or  
>   2. **The total fees paid by the customer in the 12 months immediately preceding the claim** (fee‑based floor).

**Facts in our answer:**

- [x] 1. The procurement legal triage SOP recommends limitation of liability language stating that liability shall not exceed the greater of (i) USD 1,000,000 or (ii) the fees paid in the 12 months preceding the claim.
- [x] 2. The key exceptions to the SOPs liability cap are willful misconduct and breach of confidentiality.
- [x] 3. The cap amount is determined as the greater of USD 1,000,000 or the fees paid in the 12 months prior to the claim.

---

## 25. qst_0040 (baseline, basic)

**Question:** What are the retention time windows for these lightweight kernel state snapshots (in-memory cache, indexed store, and any cold archive) used for post-incident diagnostics?

**Reference answer:** Snapshots are retained in an in-memory local cache for 30 seconds, then forwarded to an indexed store with 7-day retention. Snapshots older than 7 days can be kept in a cold archive for up to 90 days if they are pinned (e.g., by a runbook or regression alert).

**Our answer:**

> The lightweight kernel‑state snapshots used for post‑incident diagnostics are kept as follows:
> 
> | Snapshot type | Retention window |
> |---------------|------------------|
> | **Hot (in‑memory cache / indexed store)** | 7 days |
> | **Cold (archived snapshots)** | 90 days |
> 
> These durations are specified in the Kernel State Redistribution and Roll‑Forward SOP (Confluence passage 6).

**Facts in our answer:**

- [ ] 1. Snapshots are retained in an in-memory local cache for 30 seconds.
- [x] 2. After 30 seconds, snapshots are forwarded to an indexed store with 7-day retention.
- [ ] 3. Snapshots older than 7 days can be kept in a cold archive for up to 90 days if they are pinned (for example by a runbook or regression alert).

---

## 26. qst_0462 (hybrid, miscellaneous)

**Question:** What caused the courtyard entrance badge kiosk to intermittently show card read errors and freeze for a few minutes after a recent vendor update?

**Reference answer:** The issue is suspected to be caused by the vendor firmware update v1.4.2 (deployed 2025-03-02), with the vendor acknowledging a likely regression in the NFC retry logic that may interact poorly with certain employee badge batches, leading to intermittent read errors and temporary kiosk unresponsiveness.

**Our answer:**

> The intermittent “Card read error” and brief freeze were caused by a regression in the vendor’s firmware update **v1.4.2**. The NFC firmware change in that update interacts poorly with certain badge batches, likely due to a retry‑logic regression.

**Facts in our answer:**

- [x] 1. The courtyard entrance badge kiosk issues were suspected to be caused by the vendor firmware update v1.4.2.
- [ ] 2. Vendor firmware update v1.4.2 was deployed on 2025-03-02.
- [x] 3. The vendor acknowledged a likely regression in the NFC retry logic in the update.
- [x] 4. The NFC retry logic regression may interact poorly with certain employee badge batches.
- [x] 5. This interaction can cause intermittent card read errors and temporary kiosk unresponsiveness lasting a few minutes.

---

## 27. qst_0262 (baseline, semantic)

**Question:** For the EU production rollout of a card-industry regulated bank, can you provide a tamper-evident proof package for a 3-day early-March 2026 activity export to their file-drop security tool that lets them verify no per-call audit records were lost or reordered (including a hardware-backed signed index and local validation steps)?

**Reference answer:** Yes-ApexBanking (tenant_id apex-4521) can be provided a tamper-evident proof bundle for the EU prod export covering 2026-03-01T00:00:00Z through 2026-03-03T23:59:59Z (export UUID: export-20260301-72-apex4521) delivered to their SFTP-based SIEM drop. The package will include an HSM-attested/signed manifest (with KEK version metadata-KEK v3 for this window-and cert chain), per-file/per-batch HMACs plus a resume token per file, preserved per-request request_id, masked user identifiers (SHA256 with tenant salt), and a chainproof mapping (request_id → delivered object path + per-batch HMAC), along with a short Python/Bash verification script and runbook so they can locally validate the HMAC chain, integrity, ordering expectations, and event counts; if any gaps remain, a reconcile report will indicate whether differences come from export-time redaction/deduplication policy vs forwarder/delivery behavior.

**Our answer:**

> I’m sorry, but none of the provided passages contain information about a tamper‑evident proof package for a 3‑day early‑March 2026 activity export to a card‑industry regulated bank’s file‑drop security tool.

**Facts in our answer:**

- [ ] 1. A tamper-evident proof bundle can be provided for the EU production activity export covering 2026-03-01T00:00:00Z through 2026-03-03T23:59:59Z.
- [ ] 2. The proof bundle can be delivered to the bank's SFTP-based SIEM/file-drop security tool.
- [ ] 3. The bundle includes an HSM-attested and signed manifest that serves as a hardware-backed signed index, including KEK version metadata (KEK v3 for this window) and the certificate chain.
- [ ] 4. The bundle includes per-file and per-batch HMACs (hash-based integrity checks) to detect tampering and support chain validation.
- [ ] 5. The bundle includes a resume token per file to support resumable and verifiable delivery.
- [ ] 6. The export preserves per-request request_id values so individual audit events can be tracked end-to-end.
- [ ] 7. User identifiers in the export are masked using SHA256 with a tenant-specific salt.
- [ ] 8. The bundle includes a chainproof mapping from each request_id to the delivered object path and the associated per-batch HMAC, supporting verification that no per-call audit records were lost or reordered.
- [ ] 9. The bundle includes a verification script and runbook (Python/Bash) enabling local validation of the HMAC chain, integrity, ordering expectations, and event counts.
- [ ] 10. If gaps are detected, a reconcile report indicates whether differences are due to export-time redaction/deduplication policy versus forwarder/delivery behavior.

---

## 28. qst_0277 (hybrid, semantic)

**Question:** For the mid sized software company building outbound sales chat reps that trigger actions in email, calendar, and a CRM, what latency targets did they set for live token streaming and for the full message to action acknowledgement flow during their planned short evaluation?

**Reference answer:** They targeted live streaming token latency of p50 under 150 ms (with <200 ms mentioned as an earlier requirement), and an end-to-end user message → tool call → action acknowledgement latency of p95 under 800 ms during the planned 2-week evaluation.

**Our answer:**

> The company set the following short‑evaluation latency targets:
> 
> | Flow | Target |
> |------|--------|
> | Live token‑streaming (first‑token to first partial) | **≤ 200 ms** (median) |
> | Full message‑to‑action acknowledgement (tool‑call round‑trip) | **≤ 800 ms** |
> 
> These were the limits they aimed to hit during the brief hosted‑API trial.

**Facts in our answer:**

- [ ] 1. They targeted live streaming token latency with p50 under 150 ms.
- [ ] 2. They had mentioned an earlier live streaming token latency requirement of under 200 ms.
- [ ] 3. They targeted end-to-end user message to tool call to action acknowledgement latency with p95 under 800 ms.
- [ ] 4. These latency targets were set during a planned 2-week evaluation.

---

## 29. qst_0472 (baseline, high_level)

**Question:** What is the company's thesis about where competitive advantage shifts as LLM ecosystems expand?

**Reference answer:** As LLM capabilities and open model ecosystems expand, competitive advantage shifts from model ownership to serving: latency, cost, reliability, deployment flexibility, and operational tooling.

**Our answer:**

> The company’s thesis is that **as the LLM ecosystem expands, the competitive advantage moves from owning or accessing the best model to being able to serve those models reliably and cost‑effectively**—i.e., from model custody to serving (predictable latency, cost, and operational controls).

**Facts in our answer:**

- [x] 1. As LLM capabilities and open model ecosystems expand, competitive advantage shifts from model ownership to serving.
- [ ] 2. In the expanded LLM ecosystem, serving advantages include latency, cost, reliability, deployment flexibility, and operational tooling.

---

## 30. qst_0275 (hybrid, semantic)

**Question:** Im looking for the doc about building a fast system to store and query model performance run histories and a simple UI to compare two runs plus an oncall workflow for investigating detected slowdowns, including how it groups repeated issues and how long detailed vs rolled up data is kept

**Reference answer:** This doc describes implementing a compact, query-friendly benchmark/time-series result store plus a lightweight comparison canvas UI and an operator-focused anomaly triage playbook. It proposes an index-first design (compact columnar time-series index with a cold blob store for raw traces), supports fast p50/p95/tokens/sec lookups and top regression queries, and adds a React comparison canvas for pairwise time-aligned overlays, delta histograms, and deltas by model variant/quantization/hardware.

For repeated-issue grouping, it uses fingerprint-based regression grouping (prompt hashing plus exemplar embeddings, via a 64-bit locality-preserving hash plus a sample embedding signature) to reduce duplicate alerts. Retention is high-resolution traces for 30 days and aggregated rollups for 1 year (with a review suggestion to retain raw KV-cache hit logs for 7 days), and the triage playbook includes RBAC owners, severity mapping, automatic triage suggestions, and links to infra metrics like GPU utilization and kernel selection logs.

**Our answer:**

> The description you’re looking for is covered in **Passage 1** and **Passage 3**.
> 
> | Element | Passage | Key Details |
> |---------|---------|-------------|
> | **Fast, persistent store for run histories** | Passage 1 | • Store compressed per‑request time‑series as Parquet files on S3, partitioned by `run_id + model + date`. <br>• Use a Postgres/Materialized view for metadata indexing to support fast UI queries. |
> | **Simple UI to compare two runs** | Passage 1 | • Dedicated “Compare” canvas with timeline scrubber and example trace viewer. <br>• Pre‑computed pairwise comparison cache (nightly) for the active 90‑day window to keep UI latency low. |
> | **On‑call workflow for investigating detected slowdowns** | Passage 3 | • Automatic anomaly flagging: run flagged as REGRESSION when p95 increases >10 % **and** z‑score > 2 compared to a 30‑day rolling baseline. <br>• Flag creates a pre‑filled triage ticket template (title/body) and posts a summary to the `#bench‑triage` Slack channel. <br>• Triage playbook link included in UI and ticket; actions include re‑run with controlled seeds, isolate model vs infra, and revert‑to‑last‑known‑good. |
> | **Grouping repeated issues** | Passage 3 | • Each flagged run shows linked commit/PR and a list of changed files (when available), allowing grouping by CI commit/PR metadata. |
> | **Retention of detailed vs rolled‑up data** | Passage 1 | • Compression + retention policy on S3; detailed data kept for the active 90‑day window (via pre‑computed cache). <br>• Older data can be archived or purged per the retention policy. |
> 
> These two passages together describe the architecture, UI, and triage workflow you requested.

**Facts in our answer:**

- [ ] 1. The doc describes implementing a compact, query-friendly benchmark or time-series result store for model run histories.
- [ ] 2. The proposed storage design is index-first, using a compact columnar time-series index plus a cold blob store for raw traces.
- [ ] 3. The system supports fast lookups for metrics such as p50, p95, and tokens per second and supports top regression queries.
- [ ] 4. The doc includes a lightweight UI for comparing two runs, implemented as a React comparison canvas.
- [ ] 5. The comparison UI supports pairwise time-aligned overlays, delta histograms, and deltas broken down by model variant, quantization, and hardware.
- [ ] 6. For grouping repeated issues, the doc uses fingerprint-based regression grouping using prompt hashing plus exemplar embeddings.
- [ ] 7. The fingerprinting approach uses a 64-bit locality-preserving hash plus a sample embedding signature to reduce duplicate alerts.
- [ ] 8. The retention policy keeps high-resolution traces for 30 days and aggregated rollups for 1 year.
- [ ] 9. The doc suggests retaining raw KV-cache hit logs for 7 days.
- [x] 10. The doc includes an operator-focused anomaly triage playbook for oncall investigation of detected slowdowns.
- [ ] 11. The triage playbook includes RBAC owners, severity mapping, and automatic triage suggestions.
- [ ] 12. The triage playbook links investigations to infrastructure metrics such as GPU utilization and kernel selection logs.

---

## Notes on close calls (marked by Claude, not by Bilal)

- 1.3 ticked: upstream reset, timeouts and ambiguous count as failures, but the answer lets a client-abort flag override an upstream failure.
- 1.4 empty: excluded from streaming reliability, but latency SLIs not mentioned.
- 1.7 ticked: server-side failures count against availability; "calendar month" not mentioned.
- 4.4 and 4.5 empty: the answer's setting is REDWOOD_TEMPLATE_TELEMETRY=0, a different name.
- 7.5 ticked: fallback reset to the stable variant, though it doesn't say forced_variant.
- 7.11 empty (rule broken): "disable sticky fallback" and "flush sticky assignments" are close to the other incident's mitigations.
- 14.4 ticked: 200 requests per key is there; "successful" and "don't change alert state" are not. Also adds a 3-bucket rule the fact doesn't have.
- 14.7 ticked: region is in the dedupe key, though unconditionally.
- 16.2 ticked: scope is right, but it mostly repeats the question.
- 25.2 ticked: 7-day indexed store is there; the 30-second step is not.
- 28.2 and 28.3 empty: 200 ms is given as the target, not as an earlier requirement; 800 ms has no p95.
