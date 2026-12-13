from collections import Counter


def audit_container(export):
    version = export.get("containerVersion")
    if not isinstance(version, dict):
        raise ValueError("Arquivo não reconhecido como exportação de container GTM.")
    tags = version.get("tag", [])
    triggers = version.get("trigger", [])
    variables = version.get("variable", [])
    known = {str(t["triggerId"]) for t in triggers if "triggerId" in t}
    findings = []

    for name, count in Counter(t.get("name", "") for t in tags).items():
        if name and count > 1:
            findings.append({"code": "duplicate_tag_name", "name": name, "count": count})

    referenced = set()
    for tag in tags:
        firing = {str(t) for t in tag.get("firingTriggerId", [])}
        blocking = {str(t) for t in tag.get("blockingTriggerId", [])}
        referenced.update(firing | blocking)
        if not firing and not tag.get("paused"):
            findings.append({"code": "no_firing_trigger", "name": tag.get("name", "")})
        # IDs de acionadores internos do GTM podem não constar na exportação.
        unknown = sorted(t for t in (firing | blocking) - known if not t.startswith("214747"))
        if unknown:
            findings.append({"code": "unresolved_trigger_reference", "name": tag.get("name", ""), "ids": unknown})

    return {"counts": {"tags": len(tags), "triggers": len(triggers), "variables": len(variables),
                       "paused_tags": sum(bool(t.get("paused")) for t in tags)},
            "triggers_not_directly_referenced_by_tags": sorted(known - referenced),
            "findings": findings,
            "scope": "Análise estática de JSON; não valida execução, dependências indiretas ou consentimento."}
