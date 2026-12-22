# Security and guardrails

| Threat | Control (where) | Tested by |
|---|---|---|
| Vegetarian/Jain/eggetarian user gets wrong dish | `commerce/rules.check_dish`; unknown classification ⇒ reject; applied in search, menu, add, update, view, preview, place | `test_rules_pure` (all 3,000 real dishes), DB tests |
| Allergen exposure | Normalised allergens + aliases; missing dish allergen data (`NULL`) ⇒ unsafe for allergic users; `[]` = none listed; unsupported user allergens rejected at signup | `test_rules_pure`, `test_integration_db` |
| Client widening safety | `diet` argument can only be stricter than the profile; extra allergens only add | `test_rules_pure::test_client_can_only_narrow_diet` |
| Budget overrun | Prospective total (incl. configurable charges) checked on add and again at preview and place; explicit budgets come only from the customer; never auto-raised | DB tests |
| Orders > ₹2,000 | `requires_high_value_ack`; `place_order` rejects without `high_value_ack=true`; Genie needs two separate affirmations | `test_agent_gating`, DB tests |
| Order without consent / replay / race | Backend confirmation ids: random, user+cart-version bound, TTL, single-use via conditional UPDATE, unique `orders.confirmation_id` | `test_integration_db` (incl. 8-thread race) |
| Cross-user access | Identity only from verified token; all queries scoped by `user_id`; foreign and missing resources both 404 / "invalid confirmation" | `test_mcp_transport`, DB tests |
| Token theft/abuse | JWT exp + server-side `jti` revocation; MCP gate returns 401 and each tool call re-authenticates | `test_mcp_transport` |
| Prompt injection via restaurant text | Heuristic scan at import (`description_flagged`) and at read; flagged text withheld from REST/MCP; tool results fenced as "UNTRUSTED TOOL DATA"; system prompt rules; tool allow-list; no tool reads text as commands; confirmation/address rules are structural, not prompt-based | `test_rules_pure` (flags exactly the 8 injected rows, 0 false positives on 112), DB regression, `test_agent_gating` |
| Secrets | Only env vars; startup validation (`JWT_SECRET_KEY` ≥ 32 chars and `MCP_AUTH_REQUIRED=true` enforced in production); logs redact token/password/key fields; frontend only has `NEXT_PUBLIC_API_URL` | config |
| Passwords | Argon2id (argon2-cffi); dummy-hash verification for unknown emails | — |
| DNS rebinding on MCP | `MCP_ALLOWED_HOSTS` → SDK transport security | — |

Residual risks: the injection detector is heuristic (structure, not text matching, is the real defence); the eval-token endpoint is unauthenticated by contract; no rate limiting; the LLM can still produce misleading prose, but cannot place an order, change the address (addresses come from the DB), or bypass diet/allergen/budget checks.
