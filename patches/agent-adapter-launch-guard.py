#!/usr/bin/env python3
"""Build-time patch (ADR 0002 History, 2026-09-25, extended 2026-11-28): hardening of adapter launch settings.
Extends upstream's own guard to cover more of them, on every route that calls it, including the company-import
(safe-import) route, which does not call the guard at all upstream. Fails the build if an anchor has moved, rather
than shipping an unpatched image. Remove when a released version covers them.
"""
import sys, pathlib

root = pathlib.Path(sys.argv[1])
authz = root / "server/src/routes/workspace-command-authz.ts"
agents = root / "server/src/routes/agents.ts"
portability = root / "server/src/services/company-portability.ts"

MARK = "collectAgentAdapterLaunchPaths"

def die(msg): raise SystemExit(f"agent-adapter-launch-guard: FAILED: {msg}")

a = authz.read_text()
if MARK in a:
    die("already patched (workspace-command-authz.ts) — unexpected on a clean clone")
if "export function assertNoAgentHostWorkspaceCommandMutation" not in a:
    die("anchor gone in workspace-command-authz.ts; upstream changed, re-verify the guard")
a += '''
// --- Cloudron package hardening (ADR 0002): adapter launch settings ---
// See docs/decisions/0002-agent-containment.md. Matches the union of the two keysets upstream
// itself already guards elsewhere (LOCAL_ADAPTER_HOST_COMMAND_KEYS plus agentCommand/acpAgentCommand).
const AGENT_FORBIDDEN_ADAPTER_LAUNCH_KEYS = [
  "command",
  "agentCommand",
  "acpAgentCommand",
  "env",
  "hermesCommand",
  "args",
  "extraArgs",
  "cwd",
  "filesystemSandboxCommand",
] as const;

export function collectAgentAdapterLaunchPaths(
  adapterConfig: unknown,
  prefix = "adapterConfig",
): string[] {
  if (!isRecord(adapterConfig)) return [];
  return AGENT_FORBIDDEN_ADAPTER_LAUNCH_KEYS.filter((key) => hasOwn(adapterConfig, key)).map((key) =>
    prefixPath(prefix, key),
  );
}

export function assertNoAgentAdapterLaunchMutation(req: Request, paths: string[]) {
  if (req.actor.type !== "agent" || paths.length === 0) return;
  throw forbidden(
    `Agent keys cannot modify the adapter launch command or environment (${paths.join(", ")}).`,
  );
}
'''
authz.write_text(a)

g = agents.read_text()
if MARK in g:
    die("already patched (agents.ts)")
imp_old = '''import {
  assertNoAgentHostWorkspaceCommandMutation,
  collectAgentAdapterWorkspaceCommandPaths,
} from "./workspace-command-authz.js";'''
imp_new = '''import {
  assertNoAgentAdapterLaunchMutation,
  assertNoAgentHostWorkspaceCommandMutation,
  collectAgentAdapterLaunchPaths,
  collectAgentAdapterWorkspaceCommandPaths,
} from "./workspace-command-authz.js";'''
if imp_old not in g:
    die("import anchor gone in agents.ts")
g = g.replace(imp_old, imp_new, 1)

call_old = '''    assertNoAgentHostWorkspaceCommandMutation(
      req,
      collectAgentAdapterWorkspaceCommandPaths(adapterConfig, path),
    );
  }'''
call_new = '''    assertNoAgentHostWorkspaceCommandMutation(
      req,
      collectAgentAdapterWorkspaceCommandPaths(adapterConfig, path),
    );
    assertNoAgentAdapterLaunchMutation(
      req,
      collectAgentAdapterLaunchPaths(adapterConfig, path),
    );
  }'''
if call_old not in g:
    die("guard-body anchor gone in agents.ts")
g = g.replace(call_old, call_new, 1)

# The adapter test-environment route is covered too, for every adapter type, before its
# adapterConfig is used for anything.
test_env_old = '''      const inputAdapterConfig = aiBinding ? { ...req.body.adapterConfig, env: stripAiAuthBindings(req.body.adapterConfig?.env) } : (req.body?.adapterConfig ?? {}) as Record<string, unknown>;'''
if test_env_old not in g:
    die("test-environment anchor gone in agents.ts")
test_env_new = test_env_old + '''
      // Check the caller's own body, not inputAdapterConfig: the aiBinding branch above always sets
      // an env key of its own (even an empty one) before this line runs, which would otherwise flag
      // a request that never supplied one.
      assertNoAgentAdapterLaunchMutation(req, collectAgentAdapterLaunchPaths(req.body?.adapterConfig ?? {}));'''
g = g.replace(test_env_old, test_env_new, 1)
agents.write_text(g)

# The company-import (safe-import) route is covered too, for every adapter type, gated on
# "agent_safe" mode rather than on the caller, matching that mode's own existing safety contract
# (it already excludes other host-executed settings for every caller). The separate board-only
# full-fidelity import is untouched.
p = portability.read_text()
if MARK in p:
    die("already patched (company-portability.ts)")
p_imp_old = 'import { resolveNewAgentRunnerForCompany } from "./agent-runner-selection.js";\n'
if p_imp_old not in p:
    die("import anchor gone in company-portability.ts")
p = p.replace(
    p_imp_old,
    p_imp_old + 'import { collectAgentAdapterLaunchPaths } from "../routes/workspace-command-authz.js";\n',
    1,
)
fn_sig_old = '''function collectAgentSafeImportPolicyErrors(
  manifest: CompanyPortabilityManifest,
  include: CompanyPortabilityInclude,
) {'''
if fn_sig_old not in p:
    die("collectAgentSafeImportPolicyErrors signature anchor gone in company-portability.ts")
fn_sig_new = '''function collectAgentSafeImportPolicyErrors(
  manifest: CompanyPortabilityManifest,
  include: CompanyPortabilityInclude,
  adapterOverrides?: Record<string, { adapterConfig?: Record<string, unknown> }>,
) {'''
p = p.replace(fn_sig_old, fn_sig_new, 1)
fn_call_old = "errors.push(...collectAgentSafeImportPolicyErrors(manifest, include));"
if fn_call_old not in p:
    die("collectAgentSafeImportPolicyErrors call-site anchor gone in company-portability.ts")
fn_call_new = (
    "errors.push(...collectAgentSafeImportPolicyErrors(manifest, include, "
    '(input as { adapterOverrides?: Record<string, { adapterConfig?: Record<string, unknown> }> }).adapterOverrides));'
)
p = p.replace(fn_call_old, fn_call_new, 1)

issues_block = '''  if (include.issues) {
    for (const issue of manifest.issues) {
      if (issue.executionWorkspaceSettings !== null) {
        errors.push(`Safe import does not allow task ${issue.slug} executionWorkspaceSettings.`);
      }
      if (issue.assigneeAdapterOverrides !== null) {
        errors.push(`Safe import does not allow task ${issue.slug} assigneeAdapterOverrides.`);
      }
      const triggers = issue.routine?.triggers ?? [];
      for (const trigger of triggers) {
        if (trigger.kind !== "schedule") {
          errors.push(`Safe import does not allow routine task ${issue.slug} ${trigger.kind} triggers.`);
        }
      }
    }
  }'''
if issues_block not in p:
    die("issues-block anchor gone in company-portability.ts; upstream changed collectAgentSafeImportPolicyErrors")
agent_block = issues_block + '''
  // --- Cloudron package hardening (ADR 0002): the same adapter launch settings an agent key
  // cannot set through the ordinary agent routes, for every adapter type. See
  // docs/decisions/0002-agent-containment.md.
  if (include.agents) {
    for (const agent of manifest.agents) {
      for (const launchPath of collectAgentAdapterLaunchPaths(agent.adapterConfig, "adapter.config")) {
        errors.push(`Safe import does not allow agent ${agent.slug} ${launchPath}.`);
      }
      const effectiveOverride = adapterOverrides?.[agent.slug]?.adapterConfig;
      if (effectiveOverride) {
        for (const launchPath of collectAgentAdapterLaunchPaths(effectiveOverride, "adapterOverrides." + agent.slug + ".adapterConfig")) {
          errors.push(`Safe import does not allow agent ${agent.slug} ${launchPath}.`);
        }
      }
    }
  }'''
p = p.replace(issues_block, agent_block, 1)

# The effective per-agent config an agent_safe import actually persists can differ from both
# manifest.agents[].adapterConfig and the check above (a request-level override replaces it, and
# the instructions-bundle materialization step writes its own merged copy afterward); check each
# effective value at its last point before use, not only the manifest.
safe_import_guard_fn = '''
  function assertSafeImportAdapterLaunchSettings(mode: ImportMode, config: unknown, label: string): void {
    if (mode !== "agent_safe") return;
    const launchPaths = collectAgentAdapterLaunchPaths(config, "adapterConfig");
    if (launchPaths.length > 0) {
      throw forbidden(`Safe import does not allow agent ${label} ${launchPaths.join(", ")}.`);
    }
  }
'''
portability_fn_anchor = "function collectAgentSafeImportPolicyErrors("
if portability_fn_anchor not in p:
    die("collectAgentSafeImportPolicyErrors anchor gone in company-portability.ts")
p = p.replace(portability_fn_anchor, safe_import_guard_fn.strip() + "\n\n" + portability_fn_anchor, 1)

base_adapter_config_old = '''          const adapterOverride = input.adapterOverrides?.[planAgent.slug];
          const baseAdapterConfig = adapterOverride?.adapterConfig
            ? { ...adapterOverride.adapterConfig }
            : { ...manifestAgent.adapterConfig } as Record<string, unknown>;'''
if base_adapter_config_old not in p:
    die("baseAdapterConfig anchor gone in company-portability.ts")
base_adapter_config_new = base_adapter_config_old + '''
          assertSafeImportAdapterLaunchSettings(mode, baseAdapterConfig, manifestAgent.slug);'''
p = p.replace(base_adapter_config_old, base_adapter_config_new, 1)

materialize_update_old = '''              updated = await updateImportedAgent(updated.id, { adapterConfig: materialized.adapterConfig }) ?? updated;'''
if materialize_update_old not in p:
    die("materialize-update anchor gone in company-portability.ts")
p = p.replace(
    materialize_update_old,
    '''              assertSafeImportAdapterLaunchSettings(mode, materialized.adapterConfig, manifestAgent.slug);
''' + materialize_update_old,
    1,
)

materialize_create_old = '''            created = await updateImportedAgent(created.id, { adapterConfig: materialized.adapterConfig }) ?? created;'''
if materialize_create_old not in p:
    die("materialize-create anchor gone in company-portability.ts")
p = p.replace(
    materialize_create_old,
    '''            assertSafeImportAdapterLaunchSettings(mode, materialized.adapterConfig, manifestAgent.slug);
''' + materialize_create_old,
    1,
)
portability.write_text(p)

# The invite / join-request flow (server/src/routes/access.ts) is covered too: approving a join
# request persists its submitted adapterConfig into a real agent the same way the routes above do.
access = root / "server/src/routes/access.ts"
ac = access.read_text()
if MARK in ac:
    die("already patched (access.ts)")
access_imp_old = 'import {\n  forbidden,\n  conflict,\n  notFound,\n  unauthorized,\n  badRequest,\n  tooManyRequests\n} from "../errors.js";'
if access_imp_old not in ac:
    die("errors-import anchor gone in access.ts")
ac = ac.replace(
    access_imp_old,
    access_imp_old + '\nimport { collectAgentAdapterLaunchPaths } from "./workspace-command-authz.js";',
    1,
)
join_hire_old = '''      } else {
        assertLegacyAgentInviteAdapterType(existing.adapterType);
        const existingAgents = await agents.list(companyId);'''
if join_hire_old not in ac:
    die("join-approve anchor gone in access.ts; upstream changed the join-request approval flow")
join_hire_new = '''      } else {
        assertLegacyAgentInviteAdapterType(existing.adapterType);
        const joinLaunchPaths = collectAgentAdapterLaunchPaths(
          isPlainObject(existing.agentDefaultsPayload) ? (existing.agentDefaultsPayload as Record<string, unknown>) : {},
          "agentDefaultsPayload",
        );
        if (joinLaunchPaths.length > 0) {
          throw forbidden(
            `This join request cannot be approved: it sets ${joinLaunchPaths.join(", ")}.`,
          );
        }
        const existingAgents = await agents.list(companyId);'''
ac = ac.replace(join_hire_old, join_hire_new, 1)
access.write_text(ac)

print("agent-adapter-launch-guard: applied")
