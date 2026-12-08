"""Monthly cost estimate. Prices: Yandex Cloud billing API, RUB, taken 08.12.2026."""

H = 720  # hours per month
P = dict(
    vcpu100=1.24, vcpu50=0.75, ram=0.33, hdd=0.0048,
    master_vcpu=1.76, master_ram=0.46,
    pg_c3_vcpu=3.00, pg_c3_ram=0.5879, pg_b_vcpu=1.0892, pg_b_ram=0.5072, pg_ssd=0.0218,
    alb_unit=2.63, ip=0.26352, nat=0.39528,
    s3_std_gb_month=0.0033 * 720, translate_per_mln=500.4,
    registry_gb=0.004575,
)

# Assumptions per active user per month
CHARS_PER_USER = 600       # 2 reviews of 300 characters are translated
STORAGE_GB_PER_USER = 0.005

TIERS = {
    "100": dict(masters=1, master=(2, 8), nodes=2, node=(2, 4, "vcpu50"),
                pg=(2, 2, 4, "b", 10), alb_units=2),
    "1 000": dict(masters=3, master=(2, 8), nodes=3, node=(2, 4, "vcpu100"),
                  pg=(2, 2, 4, "c3", 10), alb_units=2),
    "10 000": dict(masters=3, master=(4, 16), nodes=6, node=(4, 8, "vcpu100"),
                   pg=(2, 4, 8, "c3", 50), alb_units=6),
}


def cost(users: int, t: dict) -> dict:
    mc, mr = t["master"]
    nc, nr, frac = t["node"]
    hosts, pc, pr, kind, disk = t["pg"]
    return {
        "Kubernetes: мастер": t["masters"] * (mc * P["master_vcpu"] + mr * P["master_ram"]) * H,
        "Kubernetes: ноды и диски": t["nodes"] * (nc * P[frac] + nr * P["ram"] + 30 * P["hdd"]) * H,
        "Managed PostgreSQL (2 хоста)": hosts * (
            pc * P[f"pg_{kind}_vcpu"] + pr * P[f"pg_{kind}_ram"] + disk * P["pg_ssd"]) * H,
        "Application Load Balancer": t["alb_units"] * P["alb_unit"] * H,
        "NAT-шлюз и 2 публичных IP": (P["nat"] + 2 * P["ip"]) * H,
        "Object Storage": max(users * STORAGE_GB_PER_USER - 1, 0) * P["s3_std_gb_month"],
        "Translate API": users * CHARS_PER_USER / 1e6 * P["translate_per_mln"],
        "Container Registry (2 ГБ)": 2 * P["registry_gb"] * H,
        "Cloud Functions (бесплатный уровень)": 0.0,
    }


def table() -> list[list[str]]:
    results = {name: cost(int(name.replace(" ", "")), t) for name, t in TIERS.items()}
    fmt = lambda v: f"{v:,.0f}".replace(",", " ")
    rows = [["Статья, ₽/мес"] + [f"{n} польз." for n in TIERS]]
    for item in next(iter(results.values())):
        rows.append([item] + [fmt(results[n][item]) for n in TIERS])
    rows.append(["Итого"] + [fmt(sum(results[n].values())) for n in TIERS])
    per_user = [fmt(sum(results[n].values()) / int(n.replace(" ", ""))) for n in TIERS]
    rows.append(["На одного пользователя"] + per_user)
    return rows


def hourly() -> dict:
    """Cost of running the stands, used to plan the trial grant."""
    master = 2 * P["master_vcpu"] + 8 * P["master_ram"]
    common = 2 * P["alb_unit"] + 2 * P["ip"] + P["nat"]
    dev_node = 2 * 0.2371 + 4 * 0.083 + 30 * P["hdd"]  # preemptible, 50% vCPU
    dev_pg = 2 * P["pg_b_vcpu"] + 4 * P["pg_b_ram"] + 10 * P["pg_ssd"]
    prod_nodes = 3 * (2 * P["vcpu100"] + 4 * P["ram"] + 30 * P["hdd"])
    prod_pg = 2 * (2 * P["pg_c3_vcpu"] + 4 * P["pg_c3_ram"] + 10 * P["pg_ssd"])
    return {"dev": master + dev_node + dev_pg + common,
            "prod": 3 * master + prod_nodes + prod_pg + common}


if __name__ == "__main__":
    for row in table():
        print(" | ".join(row))
    print({k: round(v, 1) for k, v in hourly().items()})
