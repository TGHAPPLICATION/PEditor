# 追溯表：需求 → 關卡 → test ID

依 spec v1.1 逐條編號，G0 要求「指定每個需求的 test ID」。未來的 test ID 是**預定名稱**，
實作該段時必須使用同名測試或在此表更新對照；改名須同步本表。

狀態：`PASS`（已有測試且通過）、`CI`（只有 CI 證據）、`MANUAL`（人工驗收）、`NOT RUN`（未執行，附原因）、`PLANNED`（尚未到該段）。
fixture 欄引用 `tests/fixtures/manifest.csv` 的 fixture_id；hash 見 manifest。

## G0：規格、環境與資料集（spec §6 P0）

| 需求 ID | spec | 需求 | test ID／證據 | fixture | 狀態 |
| --- | --- | --- | --- | --- | --- |
| G0-01 | §2 | Python 與相依鎖定版本 | `uv.lock`；CI `uv sync --locked` | — | PASS |
| G0-02 | §6 P0 | 最小測試流程（lint + pytest）在 Windows／macOS CI 執行 | `.github/workflows/ci.yml` job `test` | — | CI |
| G0-03 | §6 P0 | 空白桌面 app 可啟動 | `tests/gui/test_app_smoke.py::test_main_window_shows`、`::test_cli_smoke_exits_zero` | — | PASS（本機）、CI |
| G0-04 | §6 P0 | 兩平台打包最小 Qt app（smoke build） | `packaging/smoke_build.py`（CI 步驟 Smoke build） | — | PASS（本機）、CI |
| G0-05 | §6 G0 | Windows 11 x64 實機啟動 | `scripts/p0_windows_check.ps1`（人工實機執行，manual-steps §3）；`build/p0-check/summary.md`（2026-10-16，commit `7ca2eb3`） | — | PASS |
| G0-06 | §6 G0 | macOS Apple Silicon 實機啟動 | ADR-0003：P0–P3 以 CI macos-15 arm64 證據替代；實機用 `scripts/p0_macos_check.sh`（manual-steps §8） | — | NOT RUN（無實機） |
| G0-07 | §5 | 61 份 fixture manifest，群組數 T12／F10／L8／I9／B8／U6／S8 | `tests/unit/test_manifest.py::test_manifest_has_61_fixtures_in_spec_groups`、`::test_manifest_rows_match_schema` | 全部 | PASS |
| G0-08 | §5 | 至少 12 份盲測，未用於實作調整、不進 repo | `tests/unit/test_manifest.py::test_at_least_12_blind_fixtures_kept_offline` | T10–T12、F09–F10、L08、I08、B07–B08、U06、S07–S08 | PASS（結構）；製作 11 份，U06 無法製作（ADR-0012） |
| G0-09 | §6 P0 | 至少 20 份可重現首批樣本，非單一產生器 | `tests/unit/test_manifest.py::test_first_batch_has_20_reproducible_fixtures_from_two_generators`、`tests/integration/test_fixtures.py::test_generator_reproduces_committed_bytes` | 21 份合成 | PASS |
| G0-10 | §6 G0 | fixture hash 可驗證 | `tests/unit/test_manifest.py::test_committed_fixture_hashes_match_manifest`、`::test_no_unlisted_files_in_fixture_dir` | 全部 available | PASS |
| G0-11 | §6 G0 | 沒有正式 PDF（只有合成資料） | `scripts/gen_fixtures.py` 合成內容；人工 fixture 依 manual-steps §4 規則；PR #1 審查（2026-10-16） | 全部 | PASS |
| G0-12 | §6 G0 | 每個需求指定 test ID | 本表；PR #1 審查（2026-10-16） | — | PASS |
| G0-13 | §3、§6 G0 | 嚴格 A 或允許 A/B 已記錄 | `docs/adr/0001-edit-semantics.md` | — | PASS（已確認：允許 A/B） |
| G0-14 | §2 | LICENSE、THIRD_PARTY_NOTICES、SBOM 草案 | `LICENSE`、`THIRD_PARTY_NOTICES.md`、`packaging/sbom/sbom-runtime.cdx.json` | — | PASS（草案） |
| G0-15 | §5 | fixture 預期性質正確（雙引擎擷取、qpdf、理由碼性質） | `tests/integration/test_fixtures.py::test_support_text_targets_found_by_both_engines`、`::test_support_and_readonly_fixtures_pass_qpdf_check`、`::test_reject_fixtures_have_stated_property`、`::test_mode_a_targets_have_new_glyphs_in_original_subset`、`::test_shared_image_fixtures` | 21 份合成 | PASS |
| G0-16 | §1、P7 | 產品程式碼無網路模組（離線靜態護欄） | `tests/security/test_offline_guard.py::test_no_network_imports_in_product_code` | — | PASS |
| G0-17 | §2、§5 | 字型授權與來源可驗證 | `scripts/fetch_fonts.py`（SHA-256）、`tests/fixtures/fonts/LICENSE-*.txt`、ADR-0008 | — | PASS |

## G1：只讀分析器與能力判定（P1）

| 需求 ID | spec | 需求 | 預定 test ID | fixture | 狀態 |
| --- | --- | --- | --- | --- | --- |
| G1-01 | P1 | parser 在 worker 執行，主行程不開 PDF | `tests/security/test_worker_isolation.py::test_main_process_never_imports_pdf_libs_for_user_files`、`::test_main_process_modules_do_not_import_pdf_libs_or_worker` | T05 | PASS |
| G1-02 | G1 | 61 份全部分析或受控拒絕，不崩潰 | `tests/integration/test_analyzer.py::test_all_fixtures_analyzed_or_rejected` | repo 內 45 份 available | PASS（45 份）；盲測 11 份 NOT RUN（P8）、U06 無法製作（ADR-0012）、S03–S06 NOT RUN（P7 產生） |
| G1-03 | G1 | 可編輯／不可編輯符合 manifest | `tests/integration/test_analyzer.py::test_capability_matches_manifest`、`::test_xfa_rejected` | repo 內 45 份 available | PASS（附條件，42 份）；F03、F08 GLYPH_MISSING 延至 P2（G2-04）、B06 合併格延至 P6（ADR-0013） |
| G1-04 | G1 | 座標 round-trip 誤差 ≤0.5 pt | `tests/unit/test_geometry.py::test_coordinate_round_trip_within_half_point`、`::test_pdf_to_page_matches_pymupdf` | T01、L01、L02 | PASS |
| G1-05 | G1 | 100／200% 縮放與 0／90／180／270° 旋轉命中正確 | `tests/unit/test_geometry.py::test_hit_test_zoom_and_rotation` | L02 | PASS |
| G1-06 | P1 | API：open_document、inspect_page、assess_editability | `tests/integration/test_api_contract.py::test_open_inspect_assess`、`::test_contract_errors` | T01、U02 | PASS |
| G1-07 | P1 | CLI JSON 分析報告與頁面 PNG | `tests/integration/test_cli_analyze.py::test_json_report_and_png`、`::test_rejected_document_reports_reason_without_path` | T01、T07、U02 | PASS |
| G1-08 | G1 停止 | 字形能對應到可修改 content stream（bbox 不算定位） | `tests/integration/test_locator.py::test_glyph_maps_to_content_stream_operator`、`tests/unit/test_content_parsing.py` | T01、F04、L03 | PASS |
| G1-09 | P7 | P1 起即有基本隔離、取消、資料限制、不執行主動內容 | `tests/security/test_worker_limits.py::test_basic_timeout_and_cancel`、`::test_worker_crash_recovers`、`::test_reopen_detects_external_modification`、`::test_active_content_reported_not_executed`、`::test_file_size_and_page_limits`、`::test_form_depth_and_cycle_limited`、`::test_oversized_worker_response_rejected`、`tests/security/test_scan_regressions.py`（P1 安全掃描 8 項） | T01、T05、S02 | PASS（基本版；完整資源限制於 P7） |
| G1-10 | §4 | 只有 owner 密碼的加密檔判 ENCRYPTED_DOCUMENT；繼承 `/FT`、未列入 `/Fields` 的簽章 widget 判 SIGNED_DOCUMENT；過深欄位樹不判 support（P1 報告 U8：f003、f008） | `tests/security/test_scan_regressions.py::test_f003_owner_password_only_rejected`、`::test_f008_inherited_ft_signature_detected`、`::test_f008_widget_outside_fields_detected`、`::test_f008_long_parent_chain_not_supported`、`::test_f008_deep_field_tree_not_supported`（本項為防護測試：驗證既有 `_fields` 走訪上限，f003／f008 修正前亦通過） | 腳本產生（測試內） | PASS（CI run 39709877095 雙平台 73 passed） |
| G1-11 | §7、ADR-0016 | 協定層錯誤碼 INVALID_REQUEST、WORKER_FAILED 正式列入，與能力判定碼分開且不重疊（P1 報告 U1） | `tests/unit/test_protocol_codes.py::test_error_code_sets_match_spec_and_adrs`、`::test_unknown_error_code_refused`；既有 `tests/integration/test_api_contract.py::test_contract_errors`、`tests/security/test_worker_limits.py::test_oversized_worker_response_rejected` | — | PASS（CI run 39712870262 雙平台 75 passed） |

## G2：真正文字修改（P2）

| 需求 ID | spec | 需求 | 預定 test ID | fixture | 狀態 |
| --- | --- | --- | --- | --- | --- |
| G2-01 | G2-1 | 宣告支援文字案例 100% 通過，≥20 次操作、3 種產生來源、2 種繁中字型 | `tests/integration/test_edit_text.py::test_all_supported_text_cases`、`::test_supported_case_coverage` | T、F 群組 support | PASS（manifest 18 案＋E01–E04＝22 次操作；模式 A 7＋4、模式 B 11；pymupdf／reportlab／word／libreoffice；Noto Sans TC、Noto Serif TC、Droid；CI run 39734651133 雙平台 267 passed） |
| G2-02 | G2-2 | 目標 occurrence 舊字形移除，新文可搜尋、複製，Unicode 精確相符 | `tests/integration/test_edit_text.py::test_target_occurrence_replaced_dual_engine`、`::test_all_supported_text_cases` | T／F／L support 18 份＋E02–E04 | PASS（新文為子字串比對、模式 B 去空白後比對，經工程師接受並記錄理由，見 P2 報告 U7）（模式 A、B；舊文移除由 MuPDF、PDFium 各自計數（獨立核對 #1 後補 PDFium）；新文為去空白後子字串比對；CI run 39734651133 雙平台 267 passed，補強後 CI run 40458762159 雙平台 273 passed） |
| G2-03 | G2-3 | 密集鄰字、背景、線條不被修改；不靠白底覆蓋 | `tests/integration/test_edit_text.py::test_neighbors_and_lines_untouched`、`tests/integration/test_visual.py::test_changed_page_outside_mask_threshold` | L03、L04、L05、T07、F07、T03 | PASS（L03 密集鄰字＋紅框、L05 彩底等 6 案：繪圖／色彩運算子完全相同、無新增覆蓋；目標外文字運算子逐一保留；視覺見 G2-11；CI run 39734651133 雙平台 267 passed） |
| G2-04 | G2-4 | 不支援、缺字、溢出回傳理由碼，磁碟與工作文件不變 | `tests/integration/test_edit_text.py::test_rejections_leave_files_unchanged`、`::test_mode_b_font_unavailable`、`::test_overflow_rejected`、`::test_unsupported_encoding_rejected_on_edit_path` | F03、F05、F08、T01、F02 | PASS（F03、F08 𠮷 於原字型與 Noto Sans TC 皆缺 → GLYPH_MISSING；模式 B 字型不可用亦同；F05 編輯路徑回 UNSUPPORTED_ENCODING、溢出拒絕後運算子與磁碟 hash 不變（獨立核對 #2 後補）；CI run 39734651133 雙平台 267 passed，補強後 CI run 40458762159 雙平台 273 passed） |
| G2-05 | G2-5 | 同原字型模式不偷換字型；B 模式證明先移除舊內容 | `tests/integration/test_edit_text.py::test_mode_a_keeps_font_mode_b_removes_old`、`::test_target_occurrence_replaced_dual_engine`、`tests/integration/test_evidence.py::test_operator_diff_evidence` | 模式 A：T01、T02、T08、F01、F04、L02、L03、E02–E04；模式 B：其餘 11 份 | PASS（模式 A 不換字型；模式 B 11 案證明原字型舊字形已不存在並明示字型替換；CI run 39734651133 雙平台 267 passed） |
| G2-06 | P2、ADR-0028 §2–§3 | 超出頁面、蓋到同一行其他內容或超出指定區域一律拒絕，不偷偷縮字（2026-11-12 起，原為「超框一律拒絕」） | `tests/integration/test_edit_text.py::test_overflow_rejected`（指定區域）、`::test_push_extends_to_right_limit`、`tests/integration/test_edit_push.py::test_push_into_other_text_rejected`、`::test_moved_glyphs_cannot_cross_vertical_line`、`::test_explicit_region_keeps_inner_text`、`test_edit_text.py::test_stale_plan_and_revision_conflict` | T01、F02、T05、B01、合成樣本 | PASS（本機 Linux，2026-11-12）；原 CI run 39734651133 為舊語義的證據 |
| G2-07 | §8.1-1 | 內容／資源解碼差異證明 occurrence 運算子已改寫 | `tests/integration/test_evidence.py::test_operator_diff_evidence` | T／F／L support 18 份 | PASS（18 案：模式 A 就地改寫、模式 B 拆分並新增一個字型資源；CI run 39734651133 雙平台 267 passed） |
| G2-08 | §8.1-4 | 完整另存、清除不可達物件，無增量歷史 | `tests/integration/test_evidence.py::test_full_rewrite_no_incremental_history`、`::test_export_refuses_existing_destination_and_bad_path`、`::test_validation_failure_writes_nothing`、`tests/integration/test_cli_edit.py` | T／F／L support 18 份 | PASS（18 案；/ObjStm、/XRef 結構串流不計入不可達；CI run 39734651133 雙平台 267 passed） |
| G2-09 | §8.2 | qpdf 無新增錯誤／warning | `tests/integration/test_evidence.py::test_no_new_qpdf_warnings`、`tests/unit/test_manifest.py::test_qpdf_warnings_recorded` | 全部 support | PASS（manifest `qpdf_warnings`、18 案；CI run 39734651133 雙平台 267 passed） |
| G2-10 | §8.2 | 未修改頁同引擎像素完全相同 | `tests/integration/test_visual.py::test_untouched_pages_pixel_identical` | 測試內組合（F04／T02＋T07 第 2 頁） | PASS（CI run 39734651133 雙平台 267 passed） |
| G2-11 | §8.2、ADR-0019 | 已修改頁：改動區（ADR-0028 起含同一行被移動的字，以 MuPDF 擷取的行外框獨立計算）+2 pt 外每通道差 >8/255 的像素 ≤0.01% | `tests/integration/test_visual.py::test_changed_page_outside_mask_threshold` | T／F／L support 18 份＋E02–E04 | PASS（本機 Linux 2026-11-12，ADR-0028 新判定；舊判定的證據為 CI run 39734651133） |
| G2-12 | §8.2 | 目標外框定位誤差 ≤0.5 pt | `tests/integration/test_visual.py::test_target_bbox_within_half_point` | T／F／L support 18 份＋E02–E04 | PASS（18 案＋E02–E04、兩引擎；CI run 39734651133 雙平台 267 passed） |
| G2-16 | §8.2、ADR-0015 | MuPDF 渲染空白的 7 份（T01、F01、F02、F05、L02、L03、B01）視覺比對只以 PDFium 判定；這 7 份 PDFium 渲染非空白、其他 support fixture MuPDF 渲染非空白（例外清單不得擴大） | `tests/integration/test_visual.py::test_mupdf_blank_exceptions_fixed` | T01、F01、F02、F05、L02、L03、B01 | PASS（以目標文字外框內筆畫判定；CI run 39730468778 雙平台 147 passed） |
| G2-17 | §8.1、ADR-0017 | 標記 PDF：替代文字（ActualText／Alt／E，含結構元素與祖先）涵蓋目標即拒絕；可編輯者儲存後結構樹與 MCID 不變 | `tests/integration/test_tagged.py::test_tagged_structure_preserved`、`::test_tagged_actualtext_rejected`、`::test_tagged_actualtext_equal_is_synced`、`::test_tagged_duplicate_mcid_rejected`、`::test_tagged_actualtext_verified_after_save` | T05、T06、T08、F06、F07、L04；腳本產生 | PASS（6 份標記 PDF 結構不變；Word 4 份同步 /ActualText（ADR-0017 修訂），儲存後驗證 /ActualText 完全等於新內容擷取文字（產品直譯器的 ToUnicode 文字，只查 /ParentTree 指到的元素），不等則復原（P2 報告 U6）；重複 MCID 拒絕（f007）；拒絕規則 5 案；U6 實作後 CI run 40479995390 雙平台 275 passed；CI run 39734651133 雙平台 267 passed） |
| G2-18 | §7、ADR-0018 §1 | span target：運算子內部分文字與連續多段運算子；只改不同的字，改動範圍限同一 BT（T08 跨 4 個 BT 的選取） | `tests/unit/test_edit_plan.py::test_span_target_resolution`、`tests/integration/test_edit_multi.py`（改動跨同 BT 多段運算子：套用與拒絕） | T01、T08、F04、T04；測試內產生樣本 | PASS（CI run 39731302355 雙平台 155 passed） |
| G2-19 | P2、ADR-0028 §1（取代 ADR-0018 §2） | 字寬不同時，同一行目標之後的字形移動新舊字寬差、緊接在新字之後；其他行不動 | `tests/integration/test_edit_text.py::test_following_glyphs_shift`、`tests/integration/test_edit_multi.py::test_multi_operator_change`、`tests/integration/test_edit_push.py::test_delete_pulls_following_text_left` | F04、E03、T02、T01、T05 | PASS（本機 Linux，2026-11-12）；原 CI run 39731302355 為舊語義（位置不變）的證據 |
| G2-20 | G2-1 | 編輯案例實作前鎖定：manifest 18 個＋`edit_cases.csv` 4 個＝22 次操作（含同一文件連續編輯） | `tests/unit/test_manifest.py::test_edit_cases_locked`、`tests/integration/test_edit_text.py::test_chained_edit_e01_through_worker` | E01–E04 | PASS（鎖定 22 次操作；E01 經 worker 連續編輯、E02–E04 執行；CI run 39734651133 雙平台 267 passed） |
| G2-21 | §8.2 | 視覺門檻以 P2 實測基準鎖定後才寫入測試 | `scripts/p2_visual_baseline.py` → `reports/P2/visual_baseline.json`；報告記錄 | 全部 support | PASS（`reports/P2/visual_baseline.json`：21 次單步操作，改動區外超標像素皆為 0，唯 T02 PDFium 見 ADR-0019；維持 spec §8.2 原門檻） |
| G2-22 | §7、§8.1、P2 安全掃描 | P2 triage 確認 3 項之回歸（`reports/P2/security/TRIAGE.md`）：f004 模式 A 在 TJ 結尾位移之後插入時，新字畫在計畫起點；f002／f012 目標 content stream 被參照超過一次（同頁 /Contents 重複、Form XObject、註解外觀、其他頁）時拒絕 SHARED_RESOURCE_UNSAFE；f014 內容差異只比對前後相同運算子之間的部分，未改動串流不進入平方級比對 | `tests/security/test_p2_scan_regressions.py::test_f004_insertion_after_trailing_tj_number_drawn_at_planned_start`、`::test_f002_shared_content_stream_rejected`（3 種共用方式）、`::test_f014_identical_operators_diffed_linearly`（修正前 f004、f002 失敗，f014 逾時） | 腳本產生（測試內） | PASS（CI run 40442075176 雙平台 272 passed；macOS 首次因 /ID 秒數邊界不穩定 1 failed，重跑通過） |
| G2-13 | §7 | EditPlan 欄位完整；UI 不可送原始 PDF 指令 | `tests/unit/test_edit_plan.py::test_edit_plan_schema` | — | PASS（CI run 39719180645 雙平台 80 passed） |
| G2-14 | §7 | target_id 含 revision、page、content stream、operator span、geometry hash | `tests/unit/test_edit_plan.py::test_target_id_components` | — | PASS（CI run 39719180645 雙平台 80 passed） |
| G2-15 | §8.1 | 不宣稱鑑識級遮蔽 | 文件審查（`README.md` 限制節） | — | PASS（README「限制」節） |

## G3：儲存交易、撤銷與復原（P3）

| 需求 ID | spec | 需求 | 預定 test ID | fixture | 狀態 |
| --- | --- | --- | --- | --- | --- |
| G3-01 | G3 | 50 次操作 undo／redo 等價（command log 重播，ADR-0020 §1） | `tests/integration/test_transaction.py::test_50_undo_redo_equivalent`（50 步逐步撤銷到原檔再逐步重做，每步內容指紋相同）、`::test_replay_failure_restores_state`、`::test_service_undo_redo_and_truncation`、`::test_worker_restart_replays_log` | 腳本產生（Helvetica 樣本）、T01 | PASS（CI run 40827373536 雙平台 299 passed） |
| G3-02 | G3 | 儲存重開後目標正確 | `tests/integration/test_transaction.py::test_reopen_after_save` | T01 | PASS（CI run 40827373536 雙平台 299 passed） |
| G3-03 | G3 | 寫入／驗證／rename 前注入中斷，原檔與既有目的檔完整 | `tests/integration/test_crash_injection.py::test_interrupt_each_stage`（子行程 os._exit，3 階段）、`::test_exception_at_stage_cleans_up`、`::test_worker_crash_during_export_preserves_destination`、`::test_stale_temp_removed_on_next_save`、`::test_stale_temp_threshold` | T01 | PASS（CI run 40827373536 雙平台 299 passed） |
| G3-04 | G3 | 100 次另存循環無毀損 | `tests/integration/test_transaction.py::test_100_save_cycles`（以上一次輸出為來源，兩檔輪替覆寫） | T01 | PASS（CI run 40827373536 雙平台 299 passed） |
| G3-05 | G3 | 損壞與外部修改回傳明確錯誤（REVISION_CONFLICT） | `tests/integration/test_transaction.py::test_external_modification_detected`、`::test_destination_rules`、`tests/integration/test_crash_injection.py::test_temp_hash_mismatch_rejected` | T01 | PASS（CI run 40827373536 雙平台 299 passed） |
| G3-06 | P3 | 空間不足不破壞既有目的檔 | `tests/integration/test_crash_injection.py::test_disk_full_preserves_destination`、`tests/integration/test_transaction.py::test_failure_no_partial_output`（以模擬 ENOSPC 驗證；真實磁碟填滿 NOT RUN） | T01 | PASS（CI run 40827373536 雙平台 299 passed） |
| G3-07 | P3 | 復原草稿由使用者選擇開啟、敏感暫存有保留期限（7 天，ADR-0020 §5） | `tests/integration/test_drafts.py::test_draft_opt_in_and_expiry`、`::test_draft_rejected_when_source_changed`、`::test_draft_expires_after_7_days`、`::test_draft_store_ignores_bad_ids_and_files`、`::test_draft_errors_carry_no_path_and_do_not_undo_edit` | T01 | PASS（CI run 40850680948 雙平台 306 passed） |
| G3-08 | §7 | 失敗不更新 revision、不落地部分輸出（f003、f017、R3-1）；另存前文字與視覺驗證（ADR-0020 §4） | `tests/integration/test_transaction.py::test_failure_no_partial_output`、`::test_product_checks_detect_problems`、`tests/integration/test_crash_injection.py::test_os_errors_carry_no_path`、`::test_fsync_failure_after_replace_is_warning`（錯誤不含路徑，P3 U4） | T01、F04 | PASS（CI run 40850680948 雙平台 306 passed） |
| G3-09 | §7、§8.1、P3 安全掃描 | P3 triage 確認 1 項之回歸（`reports/P3/security/TRIAGE.md`）：f015 另存前視覺驗證的渲染像素不超過 12 MP，遮罩內像素不逐點讀取、區外超標即停止 | `tests/security/test_p3_scan_regressions.py::test_f015_visual_check_render_budget`（修正前渲染 50,013,184 像素而失敗）、`::test_f015_mask_pixels_not_visited`、`::test_f015_outside_count_matches_per_pixel_definition`（後兩項在修正前因函式介面不同而失敗） | 腳本產生（測試內） | PASS（CI run 40840198233 雙平台 303 passed） |

## G4：桌面文字編輯流程（P4，兩平台實機）

| 需求 ID | spec | 需求 | 預定 test ID | fixture | 狀態 |
| --- | --- | --- | --- | --- | --- |
| G4-01 | G4 | 每平台至少 12 個 E2E 流程 | `tests/gui/test_e2e.py::test_flow_*`（12 項） | T01、F02、F04 | PASS（本機 Windows offscreen）、CI run 41029981106 雙平台 360 passed；Windows 實機（2026-11-02，`reports/P4/windows-acceptance.md`，驗收人自填、無截圖） PASS（W02、W04、W07–W13、W15、W17–W19、W21、W27–W31）；macOS 實機 NOT RUN |
| G4-02 | G4 | IME 組字中不提前送出 | `tests/gui/test_ime.py::test_preedit_not_committed`、`::test_enter_during_preedit_not_planned`（P4 U7；以 QInputMethodEvent 模擬）+ 實機人工 | T01 | PASS（本機 Windows offscreen）、CI run 41029981106 雙平台 360 passed；Windows 實機（2026-11-02，`reports/P4/windows-acceptance.md`，驗收人自填、無截圖） PASS（W16a–W16f，微軟注音）；macOS 實機 NOT RUN |
| G4-03 | G4 | 中文路徑、空白檔名、emoji 路徑 | `tests/gui/test_paths.py::test_unicode_paths`（3 組：開啟、編輯、另存、重開；繞過檔案對話框） | T01 | PASS（本機 Windows offscreen）、CI run 41029981106 雙平台 360 passed；Windows 實機（2026-11-02，`reports/P4/windows-acceptance.md`，驗收人自填、無截圖） PASS（W02、W03、W17–W21，原生檔案對話框）；macOS 實機 NOT RUN |
| G4-04 | G4 | 取消不提交 | `tests/gui/test_e2e.py::test_cancel_does_not_commit` | F04（預登記 T01） | PASS（本機 Windows offscreen）、CI run 41029981106 雙平台 360 passed；Windows 實機（2026-11-02，`reports/P4/windows-acceptance.md`，驗收人自填、無截圖） NOT RUN（W26 結果不明，P4 U14 列 P7）；macOS 實機 NOT RUN |
| G4-05 | G4 | 不可編輯物件顯示原因 | `tests/gui/test_e2e.py::test_reason_shown_for_uneditable` | F05、U01 | PASS（本機 Windows offscreen）、CI run 41029981106 雙平台 360 passed；Windows 實機（2026-11-02，`reports/P4/windows-acceptance.md`，驗收人自填、無截圖） PASS（W05、W06、W14）；macOS 實機 NOT RUN |
| G4-07 | G4 | 中文字型正確顯示（UI 與預覽） | `tests/gui/test_fonts.py::test_cjk_font_rendering`（頁面與前後對照預覽；ADR-0032 起改為套用後寫回的頁面；offscreen 無系統字型，UI 元件字形限實機人工） | T05（預登記 T01；T01 屬 ADR-0015 MuPDF 空白檔，改用 T05）；實機 B02 | 預覽：PASS（本機 Windows offscreen）、CI run 41029981106 雙平台 360 passed；UI：Windows 實機（2026-11-02，`reports/P4/windows-acceptance.md`，驗收人自填、無截圖） PASS（W01、W03、W03b）；macOS 實機 NOT RUN |
| G4-06 | P4 | Ctrl／Cmd 快捷鍵；worker 不阻塞 UI（≤100 ms） | `tests/gui/test_shortcuts.py::test_platform_shortcuts`、`tests/gui/test_responsiveness.py::test_ui_not_blocked` | F04（預登記 T01） | PASS（本機 Windows offscreen）、CI run 41029981106 雙平台 360 passed；Windows 實機（2026-11-02，`reports/P4/windows-acceptance.md`，驗收人自填、無截圖） PASS（W10、W11、W17、W23–W25）；macOS Cmd 實機 NOT RUN |
| G4-08 | §7、ADR-0021 §1／§2 | 預覽：PREVIEW_UNRELIABLE 恰標出 ADR-0015 的 7 份；preview_edit 不提交（revision、內容不變，原計畫可套用）、其他未套用計畫失效、無效 plan_id 回 INVALID_REQUEST | `tests/integration/test_preview.py::test_preview_unreliable_exactly_mupdf_blank`、`::test_preview_edit_does_not_commit`、`::test_preview_edit_invalidates_other_plans_and_rejects_bad_ids` | available fixture 43 份（排除加密 U02、損壞 S01）、F04 | PASS（本機 Windows）、CI run 41029981106 雙平台 360 passed |
| G4-09 | ADR-0021 §2、P3 U4／U9 | 草稿結構驗證（f001）、復原失敗關閉文件、參數副本（f006）、中斷暫存檔紀錄與啟動清除（U9） | `tests/integration/test_drafts.py::test_draft_structure_validated`（14 組）、`::test_recover_failure_closes_document`、`tests/integration/test_transaction.py::test_plan_params_copied`、`tests/integration/test_crash_injection.py::test_temp_recorded_while_writing`、`::test_cleanup_recorded_removes_only_own_temps`、`::test_cleanup_recorded_malformed_registry`、`tests/gui/test_startup.py`（2 項，啟動接線；ADR-0021 §2 例外）、`tests/gui/test_drafts_ui.py`（7 項：全列草稿 P4 U9；正常關閉刪草稿、取消重試、關閉前收下結果、關閉中不詢問草稿 P4 U11） | T01、F04、測試內樣本 | PASS（本機 Windows）、CI run 41029981106 雙平台 360 passed |

## G5：圖片替換（P5）

| 需求 ID | spec | 需求 | 預定 test ID | fixture | 狀態 |
| --- | --- | --- | --- | --- | --- |
| G5-01 | G5 | 宣告支援 I 案例全部通過（真修改證據：只有選定 `Do` 改名、新圖像素、雙引擎遮罩外差異、未再使用的原圖不保留） | `tests/integration/test_edit_image.py::test_all_supported_image_cases`（7 組） | I01–I07 | PASS（本機 Windows）、CI run 41609744423 雙平台 406 passed |
| G5-02 | G5 | 同 xref 同頁／跨頁重用時只改選定 occurrence（copy-on-write） | `tests/integration/test_edit_image.py::test_only_selected_occurrence_changed`（2 組）、`::test_shared_content_stream_rejected`、`::test_form_sharing_page_resources_keeps_original` | I02、I03 | PASS（本機 Windows）、CI run 41609744423 雙平台 406 passed |
| G5-03 | G5 | 其他頁視覺不變；外框誤差 ≤0.5 pt | `tests/integration/test_edit_image.py::test_other_pages_unchanged_and_bbox` | I01–I07（外框）、I02（其他頁） | PASS（本機 Windows）、CI run 41609744423 雙平台 406 passed |
| G5-04 | G5、ADR-0009、ADR-0022 §1 | 拒絕非支援遮罩／剪裁；像素上限（檔頭檢查後才解碼、補邊後上限）；不支援或損壞的圖片檔 | `tests/integration/test_edit_image.py::test_reject_unsupported_mask_clip`、`tests/unit/test_image_asset.py`（8 項） | I09、I01、測試內圖片 | PASS（本機 Windows）、CI run 41609744423 雙平台 406 passed |
| G5-05 | ADR-0022 §1–§3、§5 | 比例不同時等比置中、兩側透明；透明遮罩由新圖決定、不沿用原 SMask；JPEG 不補邊時原樣嵌入；圖片蓋住的文字不變；預覽建好的圖片資料由套用重用；EXIF 方向提示 | `tests/integration/test_edit_image.py::test_aspect_fit_and_smask`、`::test_image_text_check_detects_changed_text`、`::test_built_image_reused_after_preview`（U3）、`::test_exif_orientation_warned`（U4） | I01、I04、I05、I06 | PASS（本機 Windows）、CI run 41609744423 雙平台 406 passed |
| G5-06 | ADR-0022 §5 | 經 DocumentService：新圖登記、預覽不提交、undo／redo、worker 重啟重播、復原草稿（含新圖檔）、錯誤訊息不含路徑、與文字修改共用 log | `tests/integration/test_image_service.py`（5 項）、`tests/integration/test_drafts.py::test_draft_structure_validated`（新增 3 組） | I01、I03、I06 | PASS（本機 Windows）、CI run 41609744423 雙平台 406 passed |
| G5-07 | ADR-0022 §6 | 桌面圖片替換流程（點選、選新圖、前後對照、套用、復原、重做、另存；不可替換時顯示原因；ADR-0032 起取消前後對照，在頁面編輯框選圖後套用） | `tests/gui/test_image_ui.py`（ADR-0032 起 3 項） | I01、I03、I09 | PASS（本機 Windows offscreen）、CI run 41609744423 雙平台 406 passed；實機 NOT RUN |

## G6：既有規則表格儲存格（P6）

| 需求 ID | spec | 需求 | 預定 test ID | fixture | 狀態 |
| --- | --- | --- | --- | --- | --- |
| G6-01 | G6 | 宣告支援 B 案例全部通過（目標格偵測與 manifest 可改動區域 ≤0.5 pt；雙引擎擷取到新文字；遮罩外差異 ≤0.01%） | `tests/integration/test_edit_cell.py::test_all_supported_cell_cases`（5 組） | B01–B05 | PASS（本機 Windows）、CI run 41809762756 雙平台 482 passed |
| G6-02 | G6 | 邊線幾何／筆畫寬不變，其他格（含同格其他行）擷取與視覺不變；另存前格線比對 | `tests/integration/test_edit_cell.py::test_borders_and_other_cells_unchanged`（5 組）、`::test_rules_check_detects_changed_borders`、`::test_frame_with_inner_lines_clips_region`（2 組：外框內含空白數字格、小表格；Q1）、`::test_manual_box_sees_form_lines`（Q2）、`::test_lines_drawn_any_way_block_region`（5 組：填色多邊形、往上凸的曲線、點線、粗填色、斜線；第二輪 R1、R2）、`::test_underline_and_nearby_lines_do_not_block`（7 組：填色與描邊底線、刪除線、右側同高的線、下方小框、延伸到右邊的底線、填空線；第二輪 R3、第三輪 S5）、`::test_any_drawing_blocks_long_text`（7 組：曲線、shading、註解、Type3、inline image、方形線帽、粗斜線；第三輪 S1–S3）、`::test_fill_over_text_does_not_cut_into_text`（2 組：粗刪除線、底色塊；第三輪 S4）、`::test_faint_hidden_and_tight_lines_block_long_text`（9 組：淡灰與淡紅影像、半透明／圖層 OFF／只在列印顯示／Rect 為間接參照／直接寫在 /Annots 裡的註解（第五輪 F1、F2、F4）、緊貼文字的影像與註解直線；第四輪 T1–T3）、`::test_annotation_over_text_rejects_and_link_does_not_block`（第四輪 T2）、`::test_unreadable_annotation_rect_rejects`（4 組：3 或 5 個數字、非數字、字串；第五輪 F3）、`::test_text_near_border_can_grow`（2 組：L03 加長；第四輪 T4） | B01–B05 | PASS（本機 Windows）、CI run 41809762756 雙平台 482 passed |
| G6-03 | G6 | 溢出阻擋 | `tests/integration/test_edit_cell.py::test_cell_overflow_rejected`（2 組） | B01、B04 | PASS（本機 Windows）、CI run 41809762756 雙平台 482 passed |
| G6-04 | G6、ADR-0013、ADR-0023 §1、§3 | 人工選定格仍需能力判定；合併格（偵測或框選）拒絕；格線推估（三種畫線方式、合併格、未封閉區域、斜線、Form、上限） | `tests/integration/test_edit_cell.py::test_manual_cell_requires_assessment`、`::test_text_crossing_border_rejected`、`::test_text_api_respects_cell_judgement`（U2）、`::test_frame_keeps_previous_text_edits`（Q3）、`::test_text_api_region_cannot_cross_borders`（Q4）、`tests/unit/test_table_grid.py`（9 項）、`tests/integration/test_analyzer.py::test_capability_matches_manifest`（B 組目標格；B06 移出 DEFERRED） | B06、測試內樣本 | PASS（本機 Windows）、CI run 41809762756 雙平台 482 passed |
| G6-05 | ADR-0023 §2 | 多行格一次只改指定行，可改動區域不含同格其他行；空白格拒絕 | `tests/integration/test_edit_cell.py::test_multiline_cell_line_layout`（2 組）、`::test_empty_cell_rejected` | B02、B05、測試內樣本 | PASS（本機 Windows）、CI run 41809762756 雙平台 482 passed |
| G6-06 | ADR-0023 §4 | 經 DocumentService：預覽不提交、undo／redo、worker 重啟重播、復原草稿、人工框選 | `tests/integration/test_cell_service.py`（3 項） | B04、測試內樣本 | PASS（本機 Windows）、CI run 41809762756 雙平台 482 passed |
| G6-07 | ADR-0023 §5 | 桌面儲存格編輯（點格內文字、行選擇、合併格顯示原因、手動選格） | `tests/gui/test_cell_ui.py`（3 項） | B04、B05、B06、測試內樣本 | PASS（本機 Windows offscreen）、CI run 41809762756 雙平台 482 passed；實機 NOT RUN |

## G7：離線與安全強化（P7，兩平台實機）

| 需求 ID | spec | 需求 | 預定 test ID | fixture | 狀態 |
| --- | --- | --- | --- | --- | --- |
| G7-01 | G7 | 斷網完整開／編／存 | 實機 `scripts/p7_offline_check.ps1`（網路介面全部中斷）+ `tests/security/test_offline_flow.py::test_offline_flow`（主行程與 worker 以 audit hook 禁止並記錄 Python 層 socket 事件，完整流程後兩邊都沒有事件）、`::test_deny_hook_blocks_sockets`、`::test_worker_hook_records_swallowed_attempts`（對照） | T01 | 自動測試 PASS（本機 Windows）、CI run 42150652779 雙平台（Windows 552 passed、macOS 549 passed）；Windows 實機 PASS（2026-11-11，`scripts/p7_offline_check.ps1`，P8 報告 §6）；macOS 實機 NOT RUN（ADR-0003） |
| G7-02 | G7 | app 與全部子程序零非 loopback 出站；無 HTTP listener | 實機 `scripts/p7_offline_check.ps1`（輪詢流程行程樹的 TCP／UDP）+ `tests/security/test_no_listener.py::test_no_listening_sockets`（重複執行流程期間背景輪詢至少 3 次〔每輪約 1–2 秒〕與結束後，測試行程與 worker 整棵行程樹沒有任何 socket，含 loopback）、`::test_connection_check_detects_sockets`、`::test_connection_check_covers_child_processes`（對照） | T01、S02–S06 | 自動測試 PASS（本機 Windows）、CI run 42150652779 雙平台（Windows 552 passed、macOS 549 passed）；Windows 實機 PASS（2026-11-11，Sockets seen 0，P8 報告 §6）；macOS 實機 NOT RUN |
| G7-03 | G7 | 惡意樣本不啟動外部程式／連線 | `tests/security/test_malicious.py::test_no_external_launch`（5 組：S02–S06；S06 Launch 若執行會建立 sentinel 檔）、`tests/security/test_sandbox.py::test_worker_cannot_spawn_processes`、`::test_spawn_hook_works_without_job`（對照） | S02–S06 | PASS（本機 Windows）、CI run 42150652779 雙平台（Windows 552 passed、macOS 549 passed）；macOS 子行程限制 NOT RUN（ADR-0024 缺口） |
| G7-04 | G7 | worker 逾時可停止、崩潰可重啟 | `tests/security/test_worker_limits.py::test_basic_timeout_and_cancel`、`::test_worker_crash_recovers`（P1）、`tests/security/test_sandbox.py::test_worker_dies_with_main_process`、`tests/unit/test_replay_batches.py`（2 個測試、3 項）、`tests/gui/test_p7_ui.py::test_shutdown_wait_is_bounded` | T01 | PASS（本機 Windows）、CI run 42150652779 雙平台（Windows 552 passed、macOS 549 passed）；隨主行程終止 macOS NOT RUN |
| G7-05 | G7 | 日誌不洩漏 sentinel、原文、密碼、完整路徑 | `tests/security/test_logging.py::test_no_sentinel_in_logs`、`::test_cli_stderr_has_no_sentinel`（2 組） | T01、S01–S03、U02 | PASS（本機 Windows）、CI run 42150652779 雙平台（Windows 552 passed、macOS 549 passed） |
| G7-06 | P7 | 限制初值：200 MB、500 頁、50 MP、30 秒、2 GB；載入前／解析中限制 | `tests/security/test_p7_limits.py`（11 項：Flate 炸彈、ASCII85＋Flate、LZW 估上限、一般串流、CMap 線性、50 MP 影像、毀損 Flate、bfrange 陣列線性、未塗繪路徑點數、文件層級超限仍可渲染且頁面超限仍拒絕、墨跡檢查像素上限）、`tests/security/test_sandbox.py::test_memory_limit_controlled`、`tests/security/test_worker_limits.py::test_file_size_and_page_limits`（P1）、`tests/security/test_ipc_fuzz.py`（32 項，含請求總逾時）、`tests/security/test_malicious.py[S03]` | S03、S04 | PASS（本機 Windows）、CI run 42150652779 雙平台（Windows 552 passed、macOS 549 passed）；記憶體上限 macOS NOT RUN（ADR-0024 缺口） |
| G7-07 | P7 | OS 沙箱／權限評估與缺口報告 | ADR-0024 §2、reports/P7 §8 文件審查 | — | 文件完成，待獨立核對 |

## G8：打包、實機與發布候選（P8，兩平台實機）

| 需求 ID | spec | 需求 | 預定 test ID | fixture | 狀態 |
| --- | --- | --- | --- | --- | --- |
| G8-01 | G8 | 乾淨 VM／實機無 Python、無網路可安裝並完成核心流程 | 實機驗收清單 S01–S15（Windows Sandbox，`scripts/p8_sandbox.ps1`）＋ `packaging/build_release.py` 打包結果自我檢查 | T01、F02、I01、B01 | 自我檢查 CI 雙平台 PASS；Windows 實機 PASS（2026-11-10～12，S12 NOT RUN；S14 新版重測僅口頭回報；`reports/P8/acceptance.md`）；macOS NOT RUN |
| G8-02 | G8 | 兩種 PDF 閱讀器正常開啟輸出 | 實機驗收清單 R01–R03（Acrobat Reader、Edge） | T05、F06、I01、B03 | Windows 實機 PASS（2026-11-11） |
| G8-03 | G8 | 完整支援矩陣 100%；61 fixture 與 12 盲測結果（依 ADR-0012 為 11 份，U06 無法製作） | `tests/integration/test_release_matrix.py`（49＋1 項）＋ `lumicat blind-run`（`tests/integration/test_cli_blind.py`） | 全部 | 矩陣 PASS（本機）；盲測 NOT RUN（工程師 2026-11-11 決定附條件發布，日後補測） |
| G8-04 | G8、ADR-0002、授權核對 F1–F4 | 已知缺陷清單、SBOM、LICENSE、相依來源與版本、卸載／草稿清理說明；安裝包附第三方授權全文（`licenses/`）、`NOTICE`；「說明 → 關於」顯示 AGPL 法律聲明與對應原始碼 | `docs/release/`、`packaging/sbom/`、`THIRD_PARTY_NOTICES.md`、`reports/P8/license-review.md` 文件審查；`tests/unit/test_release_licenses.py`、`tests/gui/test_about.py` | — | 文件與自動測試 PASS（本機 Linux）；Windows 實機 L01、L02 PASS（2026-11-13）；負責人簽核 2026-11-13（代為寫入）；F6 負責人接受指向 lxml 原始碼 |
| G8-06 | P8 實機 S10 | 編輯面板內容可捲動、「套用」固定在底部；前後對照圖限高；浮動面板高度不超出螢幕；面板顯示或叫回時底部不超出螢幕可用範圍；視窗標題顯示安裝包建置 commit | `tests/gui/test_layout.py::test_build_id_in_title`（面板部分由 ADR-0032 取代，見 P11-01） | I01、T01 | PASS（本機 Linux offscreen）、CI run 42773024799 雙平台；Windows 實機 S10 PASS（安裝包推定 57ab13a，P8 報告 U7） |
| G8-07 | P8 實機 S13、ADR-0027 | 有未另存修改時，關閉視窗或開啟另一份檔案前詢問「另存／不儲存／取消」；另存成功才繼續，取消或另存失敗停在原文件；改了又復原、復原草稿後也算未另存 | `tests/gui/test_unsaved.py`（9 項）、`tests/gui/test_drafts_ui.py::test_close_window_while_busy`（進行中不詢問） | F04、T01 | PASS（本機 Linux offscreen）；Windows 實機 S13b PASS（2026-11-12，安裝包推定 d702e29） |
| G8-08 | P8 實機回報（2026-11-12）、ADR-0018 §1 | 同一運算子中間的純插入緊接在前一個字形之後，其後原有的位移（字距、舊版刪字留下的空白）保留在新字之後，新字不疊在後面的字上；模式 A、B 皆同 | `tests/integration/test_edit_push.py::test_insert_keeps_following_spacing`、`::test_insert_into_existing_gap_does_not_overlap` | 合成樣本 | PASS（本機 Linux）；Windows 實機 PASS（2026-11-12，清單 S05b、S05c；安裝包推定 dd119a7，標題未記錄） |
| G8-09 | ADR-0028、P8 實機回報 | 新字較寬時同一行後面的字往右推（較窄往左收），可延伸到頁面右緣、同一行其他內容或垂直線之前；指定區域內的字不被推出區域；影像比對以擴大後的改動區為準；每個被移動的字形都檢查，往左收也檢查 | `tests/integration/test_edit_text.py::test_following_glyphs_shift`（G2-19 改寫）、`::test_push_extends_to_right_limit`、`tests/integration/test_edit_push.py`（13 項）、`tests/integration/test_edit_multi.py::test_multi_operator_change`、`tests/integration/test_visual.py::test_changed_page_outside_mask_threshold` | T05、B01、F04、T02、T01 | PASS（本機 Linux）；Windows 實機 PASS（2026-11-12，清單 S05b、S05c；安裝包推定 dd119a7，標題未記錄） |
| P9-01 | ADR-0029 | 頁碼範圍解析（1 起、全形分隔、去重、越界與格式錯誤訊息） | `tests/unit/test_page_ranges.py::test_parse_ranges*` | — | PASS（本機 Linux） |
| P9-02～P9-05 | ADR-0029 | worker `compose_pages`：刪除／保留／合併／插入；拒絕表單、加密等；計畫越界拒絕；輸出比對頁數與內容；不保留書籤、移除註解 /P；不覆寫來源 | `tests/unit/test_page_ranges.py`、`tests/unit/test_compose_worker.py`、`tests/integration/test_compose_pages.py`（含繼承屬性、解壓炸彈不解壓、簽章與主動內容、目的檔等於來源） | 合成樣本、S06、U04 | PASS（本機 Linux）；Windows 實機 P9a～P9d PASS（2026-11-20） |
| P9-06、P9-07 | ADR-0029、ADR-0027 | 「工具 → 頁面工具…」對話框；有未另存修改先詢問（選另存則讀新檔）；完成後開啟新檔 | `tests/gui/test_page_tools.py` | 合成樣本、F04 | PASS（本機 Linux offscreen）；Windows 實機 P9a～P9d PASS（2026-11-20） |
| P9-08 | ADR-0029 §7 | 介面視覺改版：配色 token（WCAG 4.5:1）、QSS、工具列分組與自繪圖示、編輯面板底部按鈕 | `tests/gui/test_theme.py` | — | PASS（本機 Linux offscreen）；視覺稿工程師已確認；Windows 實機 P9e PASS（2026-11-20） |
| P9-09 | ADR-0029 | 打包：主題與圖示內嵌於程式碼，無新增資料檔 | CI release job 建置與 `--self-check` | — | CI run 43390191795 雙平台 release success |
| P9-10 | ADR-0029 | 文件：spec §4／§6、THREAT_MODEL T16、已知限制 F13 | 文件審查（獨立核對） | — | 完成 |
| P9-11 | ADR-0029 | Windows 沙箱實機（清單 P9a～P9e） | 驗收頁面 | I02、T05、I01、S06 | PASS（2026-11-20，安裝包推定 3ed4441） |
| P10-01 | ADR-0030 | 多視窗：開啟中文件的草稿持有檔案鎖，其他視窗不列出、不捨棄、不 purge；結束或當機後可復原 | `tests/unit/test_drafts_multi.py`（含兩視窗同時復原同一草稿）、`tests/integration/test_drafts.py`、`tests/gui/test_drafts_ui.py` | — | PASS（本機 Linux）；Windows 實機 P10b PASS（2026-11-24） |
| P10-02 | ADR-0030 | 「檔案 → 開新視窗」（Ctrl+N）；視窗標題顯示檔名與未另存狀態（不在選單列重複；另存後改顯示新檔名，`::test_title_follows_save_as`） | `tests/gui/test_multi_window.py` | F04 | PASS（本機 Linux offscreen）；Windows 實機 P10a、P10f PASS（2026-11-24） |
| P10-03 | ADR-0031 | 檔案總管右鍵「用 LUMICAT 開啟」與「開啟方式」（HKCU、卸載移除、不自行改預設程式）；安裝完成頁選用「設為 PDF 預設程式」開啟 Windows 設定；`LUMICAT.exe <檔案>` 啟動即開檔 | `tests/gui/test_shell_open.py` | F04 | PASS（本機 Linux offscreen、機碼靜態檢查）；Windows 實機 P10c～P10e PASS（2026-11-24） |
| P11-01 | ADR-0032 §1、§5 | 點選後在頁面上開半透明編輯框（選取處下方／上方、不超出可視範圍、跟著捲動縮放），焦點在輸入欄並全選；Esc／「×」關閉不修改；移除右側編輯面板 | `tests/gui/test_e2e.py::test_flow_click_selects_target`、`::test_flow_editor_placed_at_target`、`::test_flow_escape_closes_editor_without_change`、`tests/gui/test_layout.py::test_no_floating_panel_editor_on_page`、`::test_editor_and_apply_inside_small_view`、`tests/gui/test_e2e.py::test_escape_while_busy_cancels`、`::test_sharper_render_waits_until_editor_closes` | F04、F02、T01 | PASS（本機 Linux offscreen）；Windows 實機 P11a、P11d PASS（2026-11-24） |
| P11-02 | ADR-0032 §2、§4 | 「套用」或 Enter 一步寫回並關閉編輯框；IME 組字中不送出；不能改時原因在框內 | `tests/gui/test_e2e.py::test_flow_apply_without_warnings_writes_back_and_closes`、`::test_flow_enter_applies`、`::test_flow_overflow_explained_and_not_applicable`、`::test_reason_shown_for_uneditable`、`tests/gui/test_ime.py`、`test_cell_ui.py`、`test_image_ui.py`、`test_fonts.py` | F04、F05、T01、B04～B06、I01、I03、I09 | PASS（本機 Linux offscreen）；Windows 實機 P11b PASS（2026-11-24） |
| P11-03 | ADR-0032 §3 | 有提醒時先在框內顯示、按「確認套用」才寫回；改字後重新規劃；告知訊息不問 | `tests/gui/test_e2e.py::test_flow_mode_b_shows_font_replacement`、`::test_flow_changing_text_after_warning_replans`、`::test_info_only_warning_does_not_ask`、`test_cell_ui.py::test_pending_confirmation_reset_by_other_line`、`test_image_ui.py::test_pending_confirmation_reset_by_other_image` | F02、F04 | PASS（本機 Linux offscreen）；Windows 實機 P11c PASS（2026-11-24） |
| P12-01 | ADR-0033 §1 | 「頁面工具」改名「頁面管理」；工具列「開啟｜另存新檔｜頁面管理｜文字擷取」；選單「工具」含兩者 | `tests/gui/test_theme.py::test_toolbar_groups_and_primary` | — | PASS（本機 Linux offscreen）；Windows 實機 P12a PASS（2026-11-24） |
| P12-02 | ADR-0033 §2 | worker `extract_text`：目前工作文件（含未另存修改）、去行尾空白、掃描頁空字串、超限頁不擷取、字數上限、頁碼驗證（含拒絕 bool，`::test_bool_page_index_rejected_on_multi_page`） | `tests/integration/test_extract_text.py` | F04、T05、I02 | PASS（本機 Linux）；Windows 實機 P12b PASS（2026-11-24） |
| P12-03 | ADR-0033 §3～§4 | 文字擷取對話框：預設目前頁（下方說明可自行輸入）、頁碼範圍、第 N 頁標題與「移除頁碼」、無文字提示、搜尋、複製全部、另存 .txt（UTF-8 BOM、補副檔名但不覆寫既有檔、暫存後換上、訊息只含檔名）；失敗清空舊結果、合計字數上限 | `tests/gui/test_text_extract.py` | F04 | PASS（本機 Linux offscreen）；Windows 實機 P12b～P12d PASS（2026-11-24） |
| P12-04 | 實機回報（2026-11-24） | 全部視窗與對話框（主視窗、尋找、復原草稿、頁面管理各分頁、文字擷取、編輯框、訊息框）不超出螢幕可用範圍，按鈕完整、文字不被裁切；以 1366×768@125%、1920×1080@150% 模擬；主視窗只在第一次顯示時移回（ADR-0033 §5） | `tests/gui/test_screen_fit.py`（移除修正時 6 項失敗） | F02 | PASS（本機 Linux offscreen）；Windows 實機 P12e PASS（2026-11-24；實機解析度與縮放未記錄） |
| P13-01 | ADR-0034 §1～§2 | 全部改名 LUMICAT（套件、命令列、環境變數、執行檔、標題、關於、安裝程式、右鍵選單、機碼、CI 產物）；歷史紀錄與 fixture 不改 | 全部測試隨改名更新、`tests/gui/test_brand.py::test_window_title_and_app_name`、`::test_installer_branding` | — | PASS（本機 Linux）；Windows 實機 P13a PASS（2026-12-01，工程師本機） |
| P13-02 | ADR-0034 §3 | 舊資料夾 PEditor 改名沿用（失敗時用舊的）；舊暫存檔名仍清除 | `tests/gui/test_brand.py::test_old_data_folder_is_renamed`、`::test_old_data_folder_kept_when_rename_fails`、`::test_old_temp_name_still_cleaned` | — | PASS（本機 Linux）；Windows 實機未驗證（工程師本機沒有舊 PEditor 資料） |
| P13-03 | ADR-0034 §4～§6 | 圖示（視窗、執行檔、安裝程式）與品牌配色（對比度照檢查） | `tests/gui/test_brand.py::test_app_icon_has_all_sizes`、`::test_brand_colors`、`tests/gui/test_theme.py` | — | PASS（本機 Linux offscreen）；Windows 實機 P13a、P13b PASS（2026-12-01，工程師本機） |
| P14-01 | ADR-0035 §1～§2、§4 | 作業系統內建 OCR、新增相依（依平台）、錯誤碼、授權清單、威脅模型 T18 | `tests/unit/test_protocol_codes.py`；文件審查 | — | PASS（本機 Linux）；CI PASS（run 46615272058） |
| P14-02 | ADR-0035 §3 | worker `ocr_page`：灰階點陣、長邊上限、超限頁、頁碼驗證、中文合併、排序；其他平台 OCR_UNAVAILABLE | `tests/unit/test_ocr_helpers.py`、`tests/integration/test_ocr_page.py` | F04、T05 | PASS（本機 Linux：參數與不支援路徑）；Windows／macOS 由 CI 實際辨識（PASS）；Windows 實機 P14b PASS（2026-12-01，工程師本機） |
| P14-03 | ADR-0035 §5 | 文字擷取「辨識圖片文字」：只在沒有文字的頁出現、手動、結果加註、失敗顯示原因 | `tests/gui/test_text_extract.py::test_ocr_*` | — | PASS（本機 Linux offscreen）；Windows 實機 P14a、P14c PASS（2026-12-01，工程師本機） |
| P14-04 | ADR-0035 §6 | 合成掃描頁字元正確率量測（CI 摘要）；T05 ≥80% | `tests/integration/test_ocr_page.py::test_recognizes_scanned_traditional_chinese`、`scripts/ocr_benchmark.py` | T01～T05、F02 | CI PASS（run 46615272058） |
| P14-05 | ADR-0035 §6 | 打包：PyWinRT／PyObjC 帶入；發布自我檢查 `ocr-probe` | CI release | T01 | CI PASS（run 46615272058） |
| P14-06 | 實機回報（2026-12-01） | Windows 深色模式下選單與工具列文字消失（白字白底）→ 固定淺色主題：色彩配置設為淺色、明確的淺色調色盤、QSS 指定前景色 | `tests/gui/test_dark_mode.py`（移除修正時失敗） | — | PASS（本機 Linux offscreen，模擬深色調色盤）；Windows 實機 P14d PASS（2026-12-01，工程師本機） |
| P15-01 | ADR-0036 §1～§3 | 檢查更新模組：固定網址、HTTPS 以系統憑證庫驗證、不跟隨轉址、單次逾時與總時間上限、大小上限、只接受本帳號 GitHub 發布頁路徑（逐段核對）、說明純文字化、版本比較、略過版本 | `tests/unit/test_update.py`、`tests/unit/test_version_consistency.py`、`tests/integration/test_update_live.py`（CI 實際連 GitHub） | — | PASS（本機 Linux，假回應）；CI 雙平台實際連線 PASS（run 47063402182；只證明 TLS 驗證與收到 GitHub 回應，尚無正式版，成功解析新版的路徑未實測）；Windows 實機 P15b PASS（2026-12-03，工程師本機） |
| P15-02 | ADR-0036 §4 | 網路模組只允許在 `lumicat/update.py`，其內容只有固定網址、只匯入本專案的版本號；開瀏覽器（QDesktopServices）只允許在更新通知 | `tests/security/test_offline_guard.py` | — | PASS（本機 Linux、CI 雙平台） |
| P15-03 | ADR-0036 §5～§6 | 介面：啟動 3 秒後背景檢查（可關閉、設定保存）；有新版顯示說明與「前往下載／略過此版本／稍後再說」；手動檢查顯示最新或無法連線；自動檢查失敗安靜略過；有其他對話框開著時延後顯示；檢查途中關閉開關則不顯示；設定寫入失敗時提示；設定檔毀損時不自動連網 | `tests/gui/test_update_ui.py` | — | PASS（本機 Linux offscreen、CI 雙平台；啟動 3 秒計時與 `run()` 接線只有實機證據）；Windows 實機 P15a、P15c PASS（2026-12-03，工程師本機） |
| P15-04 | ADR-0036 §7 | 正式版發布：推送 vX.Y.Z 標籤時，CI 建置並發布兩平台安裝檔與 SHA256SUMS 到 GitHub Releases；標籤須為 vX.Y.Z 且與 pyproject、`__version__` 一致 | `.github/workflows/ci.yml` 的 publish job | — | 待第一次發布驗證 |
| P15-05 | 工程師 2026-12-03 | 「關於 LUMICAT」在版本下一行說明用途：「簡易的 PDF 編輯工具」（`src/lumicat/ui/app.py` `ABOUT_DESCRIPTION`） | `tests/gui/test_about.py::test_about_text_has_legal_notices` | — | PASS（本機、CI）；Windows 實機 P15d PASS（2026-12-03，工程師本機） |
| P15-06 | 工程師 2026-12-03 | 重新執行安裝檔為原地升級：沿用上次安裝位置（含非預設資料夾）且不顯示選擇位置、不裝成兩套；安裝前只清 `_internal` 與 `licenses`（且只在資料夾已有 LUMICAT.exe 時），不清整個資料夾、不動使用者資料（`packaging/windows/lumicat.iss`；`packaging/build_release.py` 檢查輸出版面） | `tests/unit/test_installer_upgrade.py`；CI release 建置檢查 | — | PASS（本機、CI）；Windows 實機 P15e（同版重裝；跨版本升級待第一次發布） PASS（2026-12-03，工程師本機） |
| G8-05 | P8 | 標明 macOS 最低支援版本 | ADR-0025 §3（15.0、Apple Silicon） | — | 完成 |

## 共通（§8）

| 需求 ID | spec | 需求 | 預定 test ID | 狀態 |
| --- | --- | --- | --- | --- |
| X-01 | §8.3 | 首次預覽 p95 ≤3 s、單頁替換預覽 ≤2 s、另存 ≤15 s、UI ≤100 ms（實機 20 次） | `tests/perf/test_benchmarks.py`（實機） | PLANNED |
| X-02 | §8.3 | 50 次循環 worker 峰值 ≤2 GB、無單調洩漏 | `tests/perf/test_memory.py` | PLANNED |
| X-03 | §8.4 | 錯誤標成可編輯率 = 0%；盲測誤判即回歸 | `tests/integration/test_analyzer.py::test_no_false_editable` | PLANNED |
| X-04 | §8.4 | core 分支覆蓋率目標 85%（輔助） | `pytest --cov=lumicat.core`（P1 起加入） | PLANNED |
| X-06 | §7 | SHARED_RESOURCE_UNSAFE：共享資源無法安全 copy-on-write 時拒絕 | `tests/integration/test_edit_image.py::test_shared_resource_unsafe_rejected` | PLANNED |
| X-07 | §7 | VALIDATION_FAILED：輸出驗證失敗不落地 | `tests/integration/test_transaction.py::test_validation_failed_no_output` | PLANNED |
| X-08 | §7 | SAVE_FAILED：寫入失敗回報且原檔不變 | `tests/integration/test_crash_injection.py::test_save_failed_reported` | PLANNED |
| X-09 | §7 | CANCELLED：預覽／長操作可取消 | `tests/integration/test_api_contract.py::test_cancel_returns_cancelled` | PLANNED |
| X-10 | §7 | 錯誤包含可讀說明與是否可重試 | `tests/unit/test_errors.py::test_error_has_message_and_retryable` | PLANNED |
| X-05 | §8.2 | 視覺門檻於 P0／P2 以基準實測後鎖定，修改須 ADR | P2 基準報告 | PLANNED（P0 NOT RUN：尚無編輯引擎可量測） |

## P16：AD 派送與顯示名稱（ADR-0037）

| 需求 ID | spec | 需求 | 預定 test ID | 狀態 |
| --- | --- | --- | --- | --- |
| P16-01 | ADR-0037 §1 | 同一安裝檔兩種模式：預設個人安裝（路徑不變）；`/ALLUSERS` 全機安裝到 Program Files、登錄寫 HKLM（HKA）；不依舊安裝自動切換模式 | `tests/unit/test_ad_deploy_config.py::test_all_users_mode_only_on_command_line`、`tests/gui/test_shell_open.py`、`tests/integration/test_ad_deploy.py`（CI Windows 實際安裝） | 本機 PASS；CI 待驗 |
| P16-02 | ADR-0037 §2 | 已全機安裝的電腦拒絕個人安裝並提示「此電腦已由資訊人員統一安裝 LUMICAT…」 | `test_per_user_setup_refused_when_all_users_install_exists`、`tests/integration/test_ad_deploy.py` | 本機 PASS；CI 待驗 |
| P16-03 | ADR-0037 §3 | 全機安裝寫 `HKLM\Software\LUMICAT` `Managed=1`；讀到時自動檢查更新預設關閉，使用者可自行打開；解除安裝移除 | `test_managed_marker_written_only_for_all_users_install`、`test_managed_install_defaults_update_check_off`、`tests/integration/test_ad_deploy.py` | 本機 PASS；CI 待驗 |
| P16-04 | ADR-0037 §4 | `deploy.ps1`：取最新版、同版或較新不動、本機副本核對 SHA-256 後執行、全機靜默安裝、`-Uninstall`、紀錄與結束代碼；隨安裝檔發布 | `test_deploy_script_contract`、`tests/integration/test_ad_deploy.py` | 本機 PASS（內容檢查）；CI 待驗（實際執行） |
| P16-05 | ADR-0037 | 派送說明：共用資料夾與權限、GPO 設定、升級與撤除、紀錄與結束代碼、已知限制 | 文件 `docs/release/ad-deploy.md` | 待工程師審閱；網域實測待驗 |
| P16-06 | ADR-0037 §6 | 顯示名稱「LUMICAT PDF 編輯器」：捷徑、已安裝的應用程式、預設應用程式、執行檔檔案描述、視窗標題；右鍵「用 LUMICAT 編輯 PDF」；升級刪除舊名捷徑 | `test_display_name_says_pdf_editor`、`test_exe_file_description`、`tests/gui/test_brand.py`、`tests/gui/test_shell_open.py`、`tests/integration/test_ad_deploy.py` | 本機 PASS；CI 待驗 |

