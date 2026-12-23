"""Contrat canonique des features SoH — Equipe 09 Battery Capacity Meter.

Source de verite unique pour le schema des 5 entrees du modele SoH.
Utilise par : firmware ESP32 (edge/fenetre), fog_service.py, cloud/app.py,
pipeline ai/ (dataset, entrainement, evaluation, deploiement).

Unite et ordre sont contractuels : toute permutation ou changement d'unite
invalidate les modeles .joblib et le modele int8 de l'Edge.
"""

from __future__ import annotations

# Ordre canonique (fige)
FEATURE_NAMES: list[str] = [
    "v_debut",      # tension de la cellule au debut de la fenetre 180 s (V)
    "v_fin",        # tension a la fin de la fenetre 180 s (V)
    "pente_mv_min", # pente de tension sur la fenetre, en mV/min
    "i_moy_ma",     # courant moyen de decharge sur la fenetre, en mA
    "t_max_c",      # temperature maximale observee sur la fenetre (degC)
]

FEATURE_UNITS: dict[str, str] = {
    "v_debut": "V",
    "v_fin": "V",
    "pente_mv_min": "mV/min",
    "i_moy_ma": "mA",
    "t_max_c": "degC",
}

N_FEATURES = len(FEATURE_NAMES)

# Payload MQTT canonique : m2i2a/equipe09/edge/fenetre
FENETRE_TOPIC = "m2i2a/equipe09/edge/fenetre"

# Cles legacy tolerees en entree (retro-compatibilite firmware Jalon 2/3) :
#   "i_moy" (A)  -> i_moy_ma = i_moy * 1000
#   "t_max"      -> t_max_c  = t_max
LEGACY_ALIASES: dict[str, tuple[str, float]] = {
    "i_moy_ma": ("i_moy", 1000.0),   # legacy key, scale factor to canonical unit
    "t_max_c": ("t_max", 1.0),
}

# Seuils de classification de la cellule (meme regle que cloud/app.py et fog_service.py)
SOH_SAINE_MIN = 80.0     # soh_pct >= 80 -> "saine"
SOH_DEGRADEE_MIN = 50.0  # 50 <= soh_pct < 80 -> "degradee" ; < 50 -> "morte"

ETATS_CELLULE = ("saine", "degradee", "morte")


def soh_to_etat(soh_pct: float) -> str:
    """Classification Healthy/Degraded/Dead selon les seuils du systeme existant."""
    if soh_pct >= SOH_SAINE_MIN:
        return "saine"
    if soh_pct >= SOH_DEGRADEE_MIN:
        return "degradee"
    return "morte"


def extract_features(payload: dict) -> list[float] | None:
    """Extrait les 5 features canoniques d'un payload JSON (MQTT ou API).

    Accepte les cles canoniques et les cles legacy du firmware Jalon 2
    (i_moy en A, t_max). Retourne None si une feature obligatoire manque
    ou n'est pas convertible en float.
    """
    values: list[float] = []
    for name in FEATURE_NAMES:
        raw = payload.get(name)
        if raw is None and name in LEGACY_ALIASES:
            legacy_key, scale = LEGACY_ALIASES[name]
            raw_legacy = payload.get(legacy_key)
            if raw_legacy is not None:
                try:
                    values.append(float(raw_legacy) * scale)
                    continue
                except (TypeError, ValueError):
                    return None
        if raw is None:
            return None
        try:
            values.append(float(raw))
        except (TypeError, ValueError):
            return None
    # garde-fous physiques (memes bornes que fog_service.py / cloud/app.py)
    v_debut, v_fin, _pente, i_moy_ma, t_max_c = values
    if not (2.5 <= v_debut <= 4.5 and 2.5 <= v_fin <= 4.5 and 0.0 <= i_moy_ma <= 2000.0):
        return None
    return values


def build_fenetre_payload(
    v_debut: float,
    v_fin: float,
    pente_mv_min: float,
    i_moy_a: float,
    t_max_c: float,
    n: int = 180,
    ts: int | None = None,
) -> dict:
    """Construit le payload MQTT canonique edge/fenetre.

    i_moy est fourni en ampères (unite du firmware) et converti en mA.
    """
    import time as _time

    return {
        "ts": int(ts if ts is not None else _time.time()),
        "n": int(n),
        "v_debut": round(float(v_debut), 3),
        "v_fin": round(float(v_fin), 3),
        "pente_mv_min": round(float(pente_mv_min), 2),
        "i_moy_ma": round(float(i_moy_a) * 1000.0, 1),
        "t_max_c": round(float(t_max_c), 1),
    }
