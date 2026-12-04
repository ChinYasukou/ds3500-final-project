# Jinghao: player comparison walkthrough

## Preparation status

- [x] Written feature walkthrough and rehearsal sequence.
- [x] Identified an existing test to study and a separate personal test exercise.
- [x] Guided example entered and run successfully by Jinghao on Dec 3.
- [ ] Jinghao independently adapts and explains the test.
- [ ] Jinghao rehearses the feature on the presentation computer.
- [ ] Confirm the assigned presentation date and time limit in Canvas.

This document is preparation material. It does not certify personal authorship or a completed rehearsal.

## Demonstration sequence

1. Start the API and Streamlit using the README. Open the local dashboard.
2. Show LeBron James and Stephen Curry. Explain that the dataset is the completed 2024–25 regular season.
3. Point out points, rebounds, and assists per game in the bars and table, plus games played.
4. Search for Luka Dončić as the first player. Show that both the chart and table update.
5. Explain why the second selector excludes the first selected player.
6. Explain that these are per-game averages, without adjustment for playing time, role, or pace.
7. Briefly show the request in `/docs`, the code path, and a test result. Do not spend most of the demonstration scrolling through code.

## English speaking notes

“My feature compares two NBA players from the same season. Users choose two different players, and the page shows their points, rebounds, and assists per game, together with games played. Changing a selection sends an HTTP request to our FastAPI comparison endpoint. The API reads SQLite using bound parameters and returns the players in the requested order. Streamlit uses that response to draw the chart and table.

Repeated requests use a five-minute API cache. The key includes the database, season, and both selected player IDs, so different comparisons stay separate. Duplicate selections are rejected, unknown players or seasons return 404, and unavailable storage returns 503. The page distinguishes timeouts, connection failures, and API error details. These averages describe this snapshot; they do not establish which player is better overall.”

Adapt these notes to your own words and the actual time limit.

## Code path to understand

| Step | File | Explain |
| --- | --- | --- |
| Selection and chart | `ui/comparison.py` | Widget IDs, excluding duplicate players, table formatting and chart values |
| HTTP request | `ui/api_client.py` | Parameters, five-second timeout, HTTP errors, JSON validation |
| Analysis | `api/comparison.py` | Season/player validation, bound SQL, preserving A/B order |
| Shared cache | `api/cache.py` | Parameter-aware keys, 300-second TTL, no caching of calculation errors |
| SQL access | `api/storage.py` | Read-only connections, closing resources, database failure response |
| Logs | `api/logging_setup.py` | Request status/timing and local rotating file output |

## Existing test to study

Read `tests/test_comparison.py::test_comparison_returns_selected_season_and_request_order`. Identify the fixture database records, the exact request, and why the assertions verify both values and selection order.

```bash
python -m pytest tests/test_comparison.py::test_comparison_returns_selected_season_and_request_order -q
```

Be prepared to explain what failure this test would catch. Reading or explaining this existing test alone does not establish that you wrote it.

## Guided comparison test — saved and run

`tests/test_comparison.py::test_swapping_players_keeps_their_statistics` was entered from a guided example and saved on Dec 3. Jinghao ran it locally and shared a screenshot showing one passing test. It requests `player_a=p2` and `player_b=p1`, checks HTTP 200, then verifies p2/20.5 appears before p1/28.16 in the fixture response.

If the API reverses the results, `assert players[0]["player_id"] == "p2"` fails. The scoring assertions also check that statistics remain attached to the expected player. These are fixture values, not the full dataset's displayed default comparison.

```bash
python -m pytest tests/test_comparison.py::test_swapping_players_keeps_their_statistics -q
```

- [x] Guided example saved and run successfully by Jinghao.
- [x] Explanation and speaking notes prepared.
- [ ] Jinghao independently adapts and explains the test; personal authorship/explanation has not been verified.

A useful next adaptation is to assert each selected player's rebounds or assists using the known fixture values. Understand why each assertion can detect a wrong result; do not copy values from the response under test.

## Questions to rehearse

- Why does the UI request data over HTTP rather than reading SQLite directly?
- Why bind SQL values instead of inserting player IDs into SQL text?
- Why do the two player IDs and their order belong in the cache key?
- What happens when the selected season or database is unavailable?
- Why can per-game averages be misleading for players with different roles or games played?
- What does your own test check, and how would a bug make it fail?

## Before submission

- [ ] Personally complete and explain the test exercise.
- [x] Full automated suite verified; latest result is recorded in the README.
- [ ] Rehearse with the other two feature demonstrations in the assigned time.
- [ ] Confirm a teammate can start the app using only the README.
