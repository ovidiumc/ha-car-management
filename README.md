# Car Management pentru Home Assistant

Integrare custom care urmărește documentele mașinilor tale — **ITP**, **RCA**, **rovinietă** și **service/revizie** — și expune, pentru fiecare, numărul de zile rămase până la expirare.

Nu comunică cu niciun server: totul e calculat local din datele introduse de tine (`iot_class: calculated`).

---

## Ce obții

Pentru fiecare mașină adăugată se creează un **device** cu patru senzori:

| Senzor | Iconiță | Exemplu entity_id |
|---|---|---|
| ITP | `mdi:car-key` | `sensor.b_123_abc_itp` |
| RCA | `mdi:shield-check` | `sensor.b_123_abc_rca` |
| Rovinietă | `mdi:cash-check` | `sensor.b_123_abc_rovinieta` |
| Service | `mdi:wrench` | `sensor.b_123_abc_service` |

**Starea** fiecărui senzor este numărul întreg de zile rămase. Devine **negativă** după expirare — deci `< 0` e testul de „a expirat deja", iar `<= 30` e „expiră luna asta". Dacă nu ai completat data, senzorul raportează `unknown`.

Senzorii sunt `device_class: duration` cu unitatea `d`, așa că pot fi puși direct pe grafice și în cardurile de statistici.

### Atribute

Fiecare senzor expune:

| Atribut | Exemplu | Descriere |
|---|---|---|
| `data_expirare` | `30.11.2026` | Data în format românesc (`ZZ.LL.AAAA`) — pentru afișare |
| `data_expirare_iso` | `2026-11-30` | Aceeași dată în ISO — pentru calcule în template-uri |
| `numar_masina` | `B 123 ABC` | Numărul de înmatriculare |
| `tip_document` | `ITP` | Tipul documentului |

> Folosește `data_expirare` când pui data într-un card sau într-o notificare, și `data_expirare_iso` când ai nevoie să faci matematică pe ea (`as_timestamp`, comparații, sortare). Formatul românesc nu e sortabil alfabetic și nu poate fi parsat direct de `as_timestamp`.

---

## Instalare

### Prin HACS (recomandat)

1. HACS → meniul cu trei puncte → **Custom repositories**
2. Adaugă `https://github.com/ovidiumc/ha-car-management`, categoria **Integration**
3. Caută **Car Management** în HACS și apasă **Download**
4. Repornește Home Assistant

### Manual

1. Copiază folderul `custom_components/ha_car_management/` în directorul `config/custom_components/` al instanței tale
2. Repornește Home Assistant

Structura finală trebuie să arate așa:

```
config/
└── custom_components/
    └── ha_car_management/
        ├── __init__.py
        ├── config_flow.py
        ├── const.py
        ├── manifest.json
        ├── sensor.py
        ├── strings.json
        └── translations/
            ├── en.json
            └── ro.json
```

---

## Configurare

**Settings → Devices & Services → Add Integration → Car Management**

| Câmp | Obligatoriu | Observații |
|---|---|---|
| Număr înmatriculare | da | Devine ID-ul unic al mașinii |
| Data expirare ITP | nu | Selector de dată (calendar) |
| Data expirare RCA | nu | |
| Data expirare rovinietă | nu | |
| Data service / revizie | nu | |

### Formatul datei la introducere

Câmpurile de dată folosesc selectorul nativ de dată din Home Assistant, care **afișează data în formatul setat pe profilul tău**, nu într-unul impus de integrare. Ca să vezi `30.11.2026` în loc de `2026-11-30` sau `11/30/2026`:

**Profil (click pe numele tău, stânga jos) → Date format → `DD/MM/YYYY`**, sau `Language default` dacă ai limba setată pe română.

Setarea e per utilizator, deci fiecare membru al casei o alege separat. Indiferent ce alegi, integrarea stochează intern data în ISO — formatul de afișare nu schimbă ce se salvează.

Repetă pentru fiecare mașină. Numărul de înmatriculare e normalizat (majuscule, spații multiple colapsate), deci `b 123 abc` și `B  123  ABC` sunt recunoscute ca aceeași mașină și nu poți adăuga un duplicat din greșeală.

### Modificarea datelor

Butonul **Configure** de pe integrare deschide același formular. Poți schimba inclusiv numărul de înmatriculare — identitatea entităților e legată de `entry_id`, nu de numărul mașinii, așa că redenumirea **nu** îți pierde istoricul și nu îți strică referințele din dashboard-uri.

După salvare senzorii se reîncarcă automat. Nu e nevoie de restart.

---

## Exemple

### Alertă cu 30 de zile înainte

```yaml
alias: Documente mașină — expiră curând
description: Notifică zilnic la 09:00 dacă vreun document expiră în 30 de zile
triggers:
  - trigger: time
    at: "09:00:00"
actions:
  - repeat:
      for_each:
        - sensor.b_123_abc_itp
        - sensor.b_123_abc_rca
        - sensor.b_123_abc_rovinieta
        - sensor.b_123_abc_service
      sequence:
        - condition: numeric_state
          entity_id: "{{ repeat.item }}"
          below: 31
        - action: notify.mobile_app_telefonul_tau
          data:
            title: "🚗 Document expiră curând"
            message: >-
              {{ state_attr(repeat.item, 'tip_document') }} pentru
              {{ state_attr(repeat.item, 'numar_masina') }} expiră pe
              {{ state_attr(repeat.item, 'data_expirare') }}
              ({{ states(repeat.item) }} zile).
mode: single
```

> Atenție la capcana clasică: `condition: numeric_state` cu o **listă** de entități e adevărată doar când *toate* trec pragul. De asta exemplul de mai sus iterează cu `repeat`/`for_each` și verifică fiecare senzor separat.

### Card cu toate documentele

```yaml
type: entities
title: Documente mașină
entities:
  - entity: sensor.b_123_abc_itp
    secondary_info: last-changed
  - entity: sensor.b_123_abc_rca
  - entity: sensor.b_123_abc_rovinieta
  - entity: sensor.b_123_abc_service
```

### Doar documentele expirate

```yaml
{{ states.sensor
   | selectattr('attributes.tip_document', 'defined')
   | selectattr('state', 'is_number')
   | selectattr('state', 'lt', '0')
   | map(attribute='name') | list }}
```

---

## Cum se actualizează valorile

Senzorii nu fac polling. Starea se recalculează:

- la **miezul nopții local**, printr-un `async_track_time_change` — deci numărătoarea scade exact la schimbarea zilei, nu la un interval aproximativ;
- imediat după ce **modifici datele** din butonul Configure.

O dată de expirare invalidă nu aruncă integrarea în eroare: senzorul rămâne `unknown` și motivul e scris în log ca `WARNING`, cu mașina și documentul în cauză.

La citire sunt acceptate, în ordine, `AAAA-LL-ZZ` (ce scrie selectorul), apoi `ZZ.LL.AAAA`, `ZZ/LL/AAAA` și `ZZ-LL-AAAA`. Toleranța asta contează doar dacă editezi datele manual sau restaurezi o configurație veche — prin UI nu ai cum să introduci un format greșit.

---

## Dezvoltare

Cerință minimă: **Home Assistant 2025.2.0**.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install homeassistant ruff
ruff check custom_components/
```

Pentru a testa integrarea într-o instanță curată de Home Assistant, fără să atingi instalarea reală:

```bash
docker run --rm -p 8123:8123 \
  -v "${PWD}/custom_components:/config/custom_components" \
  -v "${PWD}/.ha-test-config:/config" \
  ghcr.io/home-assistant/home-assistant:stable
```

Apoi deschide `http://localhost:8123`, treci prin onboarding și adaugă integrarea.

## Licență

MIT
