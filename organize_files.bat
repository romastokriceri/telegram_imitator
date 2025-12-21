@echo off
echo Creating test directories...
mkdir tests\logs 2>nul
mkdir tests\sessions 2>nul
mkdir tests\results 2>nul
mkdir tests\screenshots 2>nul
mkdir tests\scripts 2>nul
mkdir tests\data 2>nul

echo Moving log files...
move telegram_admin_parser.log tests\logs\ >nul 2>&1
move telegram_detailed_parser.log tests\logs\ >nul 2>&1
move telegram_final_parser.log tests\logs\ >nul 2>&1
move telegram_fixed_parser.log tests\logs\ >nul 2>&1
move telegram_hidden_edit_parser.log tests\logs\ >nul 2>&1
move telegram_parser.log tests\logs\ >nul 2>&1
move telegram_sidebar_parser.log tests\logs\ >nul 2>&1

echo Moving session files...
move session.session tests\sessions\ >nul 2>&1
move temp_session.session tests\sessions\ >nul 2>&1
move admin_check_session.session tests\sessions\ >nul 2>&1
move admin_parser_session.session tests\sessions\ >nul 2>&1
move bot_session.session tests\sessions\ >nul 2>&1
move check_specific.session tests\sessions\ >nul 2>&1
move find_private.session tests\sessions\ >nul 2>&1
move manual_test.session tests\sessions\ >nul 2>&1
move monitoring_session.session tests\sessions\ >nul 2>&1
move parser_session.session tests\sessions\ >nul 2>&1
move telegram_session.session tests\sessions\ >nul 2>&1
move test_session.session tests\sessions\ >nul 2>&1

echo Moving result files...
move parse_results_20250903_203817.json tests\results\ >nul 2>&1
move telegram_dom_analysis_20250914_175612.json tests\results\ >nul 2>&1
move telegram_dom_analysis_20250915_200859.json tests\results\ >nul 2>&1
move telegram_parse_20250930_204834.json tests\results\ >nul 2>&1

echo Moving screenshot directories...
move python_backend\debug_screenshots tests\screenshots\ >nul 2>&1
move python_backend\detailed_results tests\results\ >nul 2>&1
move python_backend\dom_snapshots tests\results\ >nul 2>&1
move python_backend\final_results tests\results\ >nul 2>&1
move python_backend\fixed_results tests\results\ >nul 2>&1
move python_backend\hidden_edit_results tests\results\ >nul 2>&1
move python_backend\invite_analysis_results tests\results\ >nul 2>&1
move python_backend\parsing_results tests\results\ >nul 2>&1
move python_backend\sidebar_results tests\results\ >nul 2>&1

echo Moving script files...
move admin_bot.py tests\scripts\ >nul 2>&1
move assign_users_to_links.py tests\scripts\ >nul 2>&1
move check_admin_rights.py tests\scripts\ >nul 2>&1
move check_avatars.py tests\scripts\ >nul 2>&1
move check_sync_results.py tests\scripts\ >nul 2>&1
move combined_parser.py tests\scripts\ >nul 2>&1
move create_test_invite.py tests\scripts\ >nul 2>&1
move create_test_link.py tests\scripts\ >nul 2>&1
move database_migration.py tests\scripts\ >nul 2>&1
move debug_invite_fields.py tests\scripts\ >nul 2>&1
move diagnostic_script.py tests\scripts\ >nul 2>&1
move fast_demo.py tests\scripts\ >nul 2>&1
move filter_real_links.py tests\scripts\ >nul 2>&1
move find_my_channels.py tests\scripts\ >nul 2>&1
move find_private_channel.py tests\scripts\ >nul 2>&1
move fix_bot_user_id.py tests\scripts\ >nul 2>&1
move fix_config_issue.py tests\scripts\ >nul 2>&1
move fix_creator_ids.py tests\scripts\ >nul 2>&1
move fix_database_structure.py tests\scripts\ >nul 2>&1
move fix_database_types.py tests\scripts\ >nul 2>&1
move fixed_invite_parser.py tests\scripts\ >nul 2>&1
move full_monitoring_system.py tests\scripts\ >nul 2>&1
move get_all_admins_links.py tests\scripts\ >nul 2>&1
move get_userbot_id.py tests\scripts\ >nul 2>&1
move href.py tests\scripts\ >nul 2>&1
move improved_web_parser.py tests\scripts\ >nul 2>&1
move manual_invite_test.py tests\scripts\ >nul 2>&1
move parse_invite_users.py tests\scripts\ >nul 2>&1
move parse_real_users.py tests\scripts\ >nul 2>&1
move quick_assign_users.py tests\scripts\ >nul 2>&1
move real_telegram_parser.py tests\scripts\ >nul 2>&1
move safe_sync.py tests\scripts\ >nul 2>&1
move show_all_links.py tests\scripts\ >nul 2>&1
move simple_new_link_test.py tests\scripts\ >nul 2>&1
move telegram_parser_optimized.py tests\scripts\ >nul 2>&1
move telegram_sync.py tests\scripts\ >nul 2>&1
move test_collection.py tests\scripts\ >nul 2>&1
move test_members_parsing.py tests\scripts\ >nul 2>&1
move ultimate_parser.py tests\scripts\ >nul 2>&1
move update_database.py tests\scripts\ >nul 2>&1
move web_invite_parser.py tests\scripts\ >nul 2>&1

echo Moving data files...
move admin_channels.json tests\data\ >nul 2>&1
move bot_user_id.txt tests\data\ >nul 2>&1
move browser_cookies.json tests\data\ >nul 2>&1
move current_selectors.json tests\data\ >nul 2>&1
move invite_analytics.db tests\data\ >nul 2>&1
move telegram_analytics.db tests\data\ >nul 2>&1
move telegram_dom.html tests\data\ >nul 2>&1
move For_Bot.docx tests\data\ >nul 2>&1

echo Organization complete!
pause
