---
slug: K7_running_from_outside
track: K
track_name: "Argos inside and out"
title: "Running a DataBlock From Outside: The Datablock.Run API"
title_es: "Correr un DataBlock desde fuera: la API Datablock.Run"
difficulty: 3
tags: [argos, api, datablock-run, testing, power-bi, parameters, maps]
related: [K1_argosexport_opened, D1_argos_parameters, D2_argos_assembles, K5_what_travels, K8_round_trip]
hook_en: "The same endpoint that lets Power BI pull a DataBlock also lets a script run it, with the form's own parameter handling, on the server, the way a person would. It is the best regression test Argos has. It also fails in silence: a list sent the wrong way still answers HTTP 200, just with no rows."
hook_es: "El mismo endpoint que permite a Power BI traer un DataBlock también permite que un script lo corra, con el manejo de parámetros del propio formulario, en el servidor, como lo haría una persona. Es la mejor prueba de regresión que tiene Argos. También falla en silencio: una entrada mal escrita o una lista enviada de la forma equivocada responde HTTP 200 igual, solo que con las filas equivocadas."
takeaway_en: "Datablock.Run runs the deployed DataBlock exactly as Argos does, so name every input as the SQL binds it, send lists as real JSON lists, and judge each call by its row count, because the quiet failures all answer 200."
takeaway_es: "Datablock.Run corre el DataBlock desplegado exactamente como lo hace Argos: nombra cada entrada como la liga el SQL, manda las listas como listas JSON de verdad y juzga cada llamada por su número de filas, porque las fallas silenciosas responden todas 200."
figures:
  - id: hero
    kind: raster
    beat: "the everyday analogy"
    aspect: "16:9"
    text_in_image: none
    caption: "Same kitchen, different door: the takeout window gets the dish the dining room gets, as long as the order slip names it exactly as the menu does."
    scene: >-
      A small restaurant seen from the side street at dusk. On the left, through
      a large window, a warm dining room with a few set tables. On the right, a
      bright takeout window cut into the same wall, opening onto the same
      kitchen: a cook in a white apron is visible inside, plating the same dish
      that sits on a dining-room table. On the takeout counter, a paper order
      slip held down by a coral clip, its lines drawn as short blank strokes, no
      readable words. A paper takeout bag with an amber sticker waits beside it.
      One kitchen, two doors. Calm, clean, editorial illustration style, soft
      evening light, no people facing the viewer, no logos, no text anywhere.
  - id: request_path
    kind: svg
    beat: "what it really is"
    builder: k7_request_path
    caption: "A Datablock.Run call, step by step, and the four places where it fails without an error."
  - id: two_gates
    kind: svg
    beat: "where intuition fails"
    builder: k7_two_gates
    caption: "SQL-level QA proves the new SQL before it is deployed; Datablock.Run proves the deployed DataBlock. Each catches what the other cannot."
status: written
author: "Pedro Hernández"
created: 2026-11-16
---

## The hook

Somewhere in your school a Power BI report pulls rows straight out of an Argos DataBlock. It does that through one web endpoint, `Datablock.Run`, on the MAPS server. That endpoint does not care who is calling. A ten-line script can call it too, with the same login a person uses, and get back the same rows that person would get from the Web Viewer.

That makes it the most honest test Argos has: it runs the DataBlock that is deployed, through its own form, on its own connection, on the server. It also makes it easy to fool yourself, because its failures are polite. A list sent in the wrong shape still answers HTTP 200, and a misspelled input may do worse. This article shows how a call is built, what comes back, and where it fails without saying so.

## The everyday analogy

A restaurant has a dining room and a takeout window. Both open onto the same kitchen. Order the soup at the table or at the window and the same cook makes it from the same pot. If you want to know whether the soup is right today, ordering it at the window is a fair test: you get exactly what a diner gets.

{{figure:hero}}

There is one catch. At the window nobody reads your order slip back to you. Write "chiken soup" and the kitchen does not call out to ask what you meant; it simply leaves that line out, hands you the bag, and you find out at home. Write "no onions" on a line the kitchen does not recognize and you get the onions.

`Datablock.Run` is the takeout window. The form, the connection and the SQL are the kitchen, the same one the Web Viewer uses. Your inputs are the order slip, and every line on it must name a parameter exactly as the kitchen knows it. A line the kitchen does not recognize is not refused. It is ignored, and the report runs as if you had left that box empty.

## What it really is

**One URL, five query parameters.** The vendor's Power BI guide documents the call like this (shown on several lines for reading):

```text
https://<your-maps-host>/mw/Argos/Datablock.Run
    ?path=Development.Training.Section+Seats+by+Term
    &mode=exec
    &Inputs=[{"name":"main_EB_term_code","dataType":"String","value":"202610"}]
    &maxRecords=100
    &format=flatten
```

| Part | What it is | Status |
|---|---|---|
| `path` | The DataBlock's breadcrumb, dot separated, top folder included; spaces become `+` | documented, measured |
| `mode=exec` | Run it | documented |
| `Inputs` | A JSON list of `name`, `dataType`, `value`, one per parameter | documented, measured |
| `maxRecords` | Row cap; 100,000 when you leave it out | documented |
| `format=flatten` | One object per row instead of columns plus rows; needs MAPS 6.9 or later | documented, measured |

**Login is HTTP Basic, with an ordinary Argos account.** No token, no separate API key. Without credentials the server answers 401 with a `WWW-Authenticate: Basic` header and a plain-text message, even though the response says its content type is JSON (measured). The account you call with is the one whose permissions apply: it can run only what that person could run.

**An input's name is the bind as the SQL writes it.** Not the label on the screen, not the control's position: the variable, form prefix included, exactly as it appears after the colon in the query. Our example DataBlock, an invented "Section Seats by Term" on SSBSECT, binds three:

```sql
 WHERE ss.ssbsect_term_code = :main_EB_term_code
   AND (:main_EB_subject IS NULL OR ss.ssbsect_subj_code = UPPER(:main_EB_subject))
   AND (NVL(:main_CB_open_only, '0') = '0' OR ss.ssbsect_seats_avail > 0)
```

So the inputs are named `main_EB_term_code`, `main_EB_subject` and `main_CB_open_only`. Measured on a real server: the name with its `main_` prefix, as written in the SQL, returned rows. What a name that matches no bind does is in the last beat.

**Each control type has its own value shape** (measured on Argos 6.13):

- **Edit box or drop-down:** `"dataType":"String"`, the value as text.
- **Date box:** `"dataType":"Date"` and the value as `YYYY-MM-DD`.
- **Check box:** the control's own checked value as text, the same string the SQL compares against. In our example that is `"1"`; the SQL reads a missing value as `'0'`, so leaving the input out means "unchecked".
- **Multi-select list:** a real JSON list as the value, `"value":["ACCT","BIOL"]`. When the SQL binds a column of the list, as in `:main_MC_subject.Code`, send the same list under both names, the bare one and the `.Code` one. (Our example has no list; picture its subject box as a multi-select named `main_MC_subject`.)

{{figure:request_path}}

**What comes back.** With `format=flatten`, one JSON object with a single key (measured; the values here are invented):

```json
{"rows": [
  {"term": "202610", "subject": "ACCT", "course": "101", "section": "01",
   "crn": "10001", "enrolled": 18, "capacity": 24, "seats_open": 6},
  {"term": "202610", "subject": "ACCT", "course": "101", "section": "02",
   "crn": "10002", "enrolled": 24, "capacity": 24, "seats_open": 0}
]}
```

There is no column list: the names are the keys of each row, in the case the SQL text wrote them (measured: a query with lowercase aliases came back lowercase, one with capitals came back in capitals). Match column names without regard to case. Without `format=flatten` you get the column metadata as well (each column's table and column name, alias and data type) and the rows beside it (documented, and measured that the metadata appears).

## See it: the diagram

The diagram above follows one call. Three things to take from it:

- Steps 3 to 5 are the same ones the Web Viewer takes. The API does not run "the SQL"; it runs the DataBlock: the form decides how each input reaches the query, and the DataBlock's own connection decides which database answers.
- Every quiet failure sits in steps 4 and 6. Step 4 is where a misspelled name or a mis-shaped list turns into an empty parameter. Step 6 is where a cap turns into a partial answer that looks complete.
- Step 3 leaves a footprint. A run by path updates the DataBlock's last-run date, the same date an export carries (see [[K1_argosexport_opened]]).

## Show me the code

One call from Python, standard library only. It asks for the password at a prompt, never stores it, and prints only the status, the row count and the column names, never row values, because report rows can hold personal data.

```python
import base64
import getpass
import json
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://<your-maps-host>"
PATH = "Development.Training.Section Seats by Term"     # urlencode turns spaces into +
INPUTS = [
    {"name": "main_EB_term_code", "dataType": "String", "value": "202610"},
    {"name": "main_CB_open_only", "dataType": "String", "value": "1"},
]

user = input("MAPS login: ")
token = base64.b64encode(f"{user}:{getpass.getpass()}".encode()).decode()
query = urllib.parse.urlencode({
    "path": PATH, "mode": "exec", "maxRecords": "1000", "format": "flatten",
    "Inputs": json.dumps(INPUTS, separators=(",", ":")),
})
req = urllib.request.Request(f"{BASE}/mw/Argos/Datablock.Run?{query}",
                             headers={"Authorization": f"Basic {token}", "Accept": "application/json"})
t0 = time.time()
try:
    with urllib.request.urlopen(req, timeout=300) as resp:
        status, body = resp.status, resp.read().decode("utf-8")
except urllib.error.HTTPError as e:
    status, body = e.code, e.read().decode("utf-8", "replace")

rows = json.loads(body).get("rows", []) if status == 200 else []
print(status, f"{time.time() - t0:.1f} s", len(rows), "rows", list(rows[0]) if rows else "")
if len(rows) == 1000:
    print("exactly maxRecords rows: treat this answer as cut off")
```

Notice what the code does not trust: the status alone. A 200 with zero rows is a result to explain, not a pass.

## Where intuition fails

**"HTTP 200 means it worked."** Not here. Two mistakes were measured on a real server to come back as 200 with an empty `rows` list, in under a second: a multi-select value sent as a JSON-encoded *string* (`"[\"ACCT\",\"BIOL\"]"`) instead of a list, and an empty list. A third follows from how Argos binds, and is worth checking on your own server: an input whose name matches no bind is not an error; the bind it was meant for simply stays empty. In our example the direction of the damage then depends on the SQL. Misspell `main_EB_term_code` and the term compares to NULL: zero rows. Misspell `main_EB_subject` and the guard `:main_EB_subject IS NULL` turns true: every subject comes back, more rows than you asked for, and nothing looks wrong. Always compare the count with a run you trust.

**"Renaming a form control is cosmetic."** The control's variable name is the input name every caller uses. Rename it, or move the DataBlock, or rename a folder above it, and every Power BI report and script that calls it by path breaks, the renamed input quietly, the moved path loudly. Treat path and variable names as a contract.

**"A long list is just a longer value."** The inputs travel in the URL. Measured with a list of 11-character IDs: 800 values (a URL of about 14,000 characters) worked; 1,000 values (about 17,500) closed the connection with no HTTP answer at all. That is the API's limit, not the Web Viewer's. For a list that long, put the values in a table and let the SQL join to it.

**"The maxRecords cap is a safety net."** It is a silent truncation. A call that returns exactly `maxRecords` rows may have stopped there. Set the cap above what you expect and treat "exactly the cap" as a failed comparison, not a match.

**"A test run is invisible."** Each run by path updates the DataBlock's last-run date and lands in the MAPS audit, recorded under the MAPS web application with the account that called. A few hundred test runs make every DataBlock look recently used and erase the best signal you have for which reports can be retired. Save a copy of the usage data first, and test under an account of its own so the audit can tell tests from people.

**"Running a report only reads."** Almost always. But a DataBlock can write: in an estate of about a thousand DataBlocks we found a handful that do, and one kept its `UPDATE` inside a parameter query, a hidden variable query that runs before the report, where a check of the main SQL never looks. Before a script runs DataBlocks in bulk, scan the whole decoded payload for `INSERT`, `UPDATE`, `DELETE`, `MERGE` and PL/SQL blocks, and skip what you find.

**"If the SQL passed QA, the report works."** SQL-level QA and this API answer different questions.

{{figure:two_gates}}

Running the old and the new SQL side by side on a read-only database proves the conversion, and it can do that before anything is deployed. It cannot see the form's binding, the connection the DataBlock points at after an import, or a list query that broke. `Datablock.Run` sees exactly those, but it can only run what is already deployed. Use both, in that order.

**How we know.** Documented by the vendor (Power BI connector guide): the URL, `mode`, `Inputs`, the 100,000-row default, `format=flatten` from MAPS 6.9. Measured on Argos 6.13 with real calls: Basic login and the 401 answer, the dotted path with spaces, input names equal to the SQL binds, date and check box values, multi-select lists under both names, the flattened shape and the case of its keys, the two quiet 200s (a list sent as a string, an empty list), the URL length limit, the last-run date and the audit entry. Inferred, not measured through the API: that a misspelled input name leaves its bind empty. Observed: a handful of DataBlocks that write, one inside a parameter query. To check on your own server, run one DataBlock you know through the Web Viewer with a fixed set of values, note the row count, then make the same call with the code above: the counts must match. Then misspell one input name on purpose and watch what the count does.

## The one-sentence takeaway

Datablock.Run runs the deployed DataBlock exactly as Argos does, so name every input as the SQL binds it, send lists as real JSON lists, and judge each call by its row count, because the quiet failures all answer 200.
