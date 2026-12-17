# External Skills Candidate Audit

Date: 2026-12-16
Related: Issue #1, PR #66

## Objective

Identify external skills for the eight remaining thematic
categories requested in Issue #1.

## Existing Coverage

- Playwright: webapp-testing.
- Frontend Design: frontend-design.
- 19 external skills have verified upstream provenance.
- 87 installed files have been verified.
- 10 skill usage records are documented.

## Proposed Candidates

| Category | Skill | Upstream repository |
|---|---|---|
| FastAPI | fastapi-templates | wshobson/agents |
| OpenAPI | openapi-spec-generation | wshobson/agents |
| Kubernetes | k8s-manifest-generator | wshobson/agents |
| Terraform | terraform-module-library | wshobson/agents |
| OpenTelemetry | distributed-tracing | wshobson/agents |
| k6 | k6-validate | charlyautomatiza/grafana-k6-plugin |
| Security / OWASP | security-reviewer | Jeffallan/claude-skills |
| React Best Practices | vercel-react-best-practices | vercel-labs/agent-skills |

## Upstream Revisions

| Repository | Commit SHA |
|---|---|
| wshobson/agents | ec7a90c03fcb6a453bf79e14de611b23d04c1c53 |
| vercel-labs/agent-skills | 18e8440f8e9eebe072fe1617bf19af957e942a97 |
| Jeffallan/claude-skills | 06f89ecb6b66044e720cc2d8c082546ee1c1e038 |
| charlyautomatiza/grafana-k6-plugin | 1d79fc4bdd521f93e8c892bc7c8d7326cab220dd |

## Estimated Footprint

| Repository | Selected files | Bytes |
|---|---:|---:|
| wshobson/agents | 17 | 122665 |
| vercel-labs/agent-skills | 76 | 230401 |
| Jeffallan/claude-skills | 7 | 30212 |
| charlyautomatiza/grafana-k6-plugin | 12 | 90110 |
| Total | 112 | 473388 |

The selected directories total approximately 462.3 KiB,
excluding additional license files and integration documentation.

## License Review

- wshobson/agents: MIT license text retrieved.
- Jeffallan/claude-skills: MIT license text retrieved.
- charlyautomatiza/grafana-k6-plugin: MIT license text retrieved.
- Vercel: MIT declared in SKILL.md; standalone license
  and copyright notice not located.

## Integration Limitations

- Candidates are not installed or approved.
- Full file-level review remains pending.
- License applicability must be checked at pinned revisions.
- Codex compatibility has not been verified.
- Terraform guidance requires project-specific applicability review.
- Security guidance is restricted to defensive static review.
- Performance testing must use isolated local environments.
- Observability guidance must preserve customer data privacy.
- External scripts have not been executed.
- Actual usage of the proposed skills has not been verified.

## Conclusion

Candidates have been identified for all eight remaining categories.
This is preliminary discovery evidence, not completed integration.

Issue #1 remains open until its acceptance criteria are satisfied.
