from dataclasses import dataclass


@dataclass(frozen=True)
class MrInfo:
    mr_id: str
    mr_num: str
    rl_racetype: str
    tc_systime: str  # System time of request (HH:MM:SS)
    tc_arrivetime: str  # Bus arrival time (HH:MM)
    firststation_title: str
    firststation_title_en: str
    laststation_title: str
    laststation_title_en: str
    tt_id: str
    u_inv: str
    rc_kkp: str
