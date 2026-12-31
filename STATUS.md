# Status: done

- Tests: `16 passed in 0.33s` (`uv run pytest`, from a clean copy)
- Demo: `uv run bugwhere demo`, offline, under a second

| Criterion | Evidence |
|---|---|
| 1. Ranked files with chance and reasons | `test_plain_words_find_the_file`, `test_chances_add_up_and_order_is_stable`, `test_command_line_errors` |
| 2. Names and traces | `test_last_project_file_in_a_trace_counts_most`, `test_windows_paths_in_a_trace`, `test_a_written_path_picks_the_right_one_of_two_same_names`, `test_named_file_that_does_not_exist_changes_nothing` |
| 3. Past commits | `test_similar_past_change_lifts_a_file_that_shares_no_words`, `test_huge_past_changes_are_ignored`, `test_git_log_text_is_read_and_a_plain_folder_has_no_history` |
| 4. Only reads | `test_project_code_is_never_run`, `test_only_real_code_files_are_read` |
| 5. Measured on set-aside projects | 92.1% in the first five against 87.8% for the best simple rule, 14 projects, 289 reports, `study/test.json` |
| 6. Demo page | `test_demo_finds_the_made_up_bug_and_the_page_stands_alone`, `test_page_escapes_a_hostile_report`, viewed at 1200 and 390 pixels |

The test projects were scored once. The clues, weights and rules were fixed before that. Only the page changed afterwards.

## Known gaps
- Only Python projects of small or medium size were measured.
- The lead in first place (2.4 points) may be luck.
- Reading git history was checked by hand on a real repository. The tests cover only the reading of its output.
