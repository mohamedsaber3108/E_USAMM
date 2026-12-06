"""P15 task 10: coverage of a certification blueprint.

Per domain: percent = distinct mapped items / domain target (default 1),
capped at 100. Overall = weighted average of the domain percents.
A gap is a domain below 100 percent. Lists keep the blueprint's domain order.
"""

from api.knowledge.models import BlueprintMapping


def blueprint_coverage(blueprint):
    counts = {}
    rows = BlueprintMapping.objects.filter(blueprint=blueprint).values_list(
        "domain_code", "content_type_id", "object_id"
    ).distinct()
    for code, _ct, _obj in rows:
        counts[code] = counts.get(code, 0) + 1

    domains = []
    overall = 0.0
    for d in blueprint.domains:
        target = d.get("target", 1)
        mapped = counts.get(d["code"], 0)
        percent = min(100.0, round(100.0 * mapped / target, 1))
        overall += d["weight"] * percent / 100.0
        domains.append({
            "code": d["code"],
            "name": d["name"],
            "weight": d["weight"],
            "mapped": mapped,
            "target": target,
            "percent": percent,
        })
    return {
        "overall_percent": round(overall, 1),
        "domains": domains,
        "gaps": [x for x in domains if x["percent"] < 100.0],
    }


def blueprint_gaps(blueprint):
    """Domains below 100 percent, in blueprint domain order."""
    return blueprint_coverage(blueprint)["gaps"]
