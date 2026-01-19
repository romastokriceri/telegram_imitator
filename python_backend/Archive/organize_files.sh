#!/bin/bash

echo "Creating test directories..."
mkdir -p tests/logs
mkdir -p tests/sessions
mkdir -p tests/results
mkdir -p tests/screenshots
mkdir -p tests/scripts
mkdir -p tests/data

echo "Moving log files..."
mv telegram_admin_parser.log tests/logs/ 2>/dev/null || true
mv telegram_detailed_parser.log tests/logs/ 2>/dev/null || true
mv telegram_final_parser.log tests/logs/ 2>/dev/null || true
mv telegram_fixed_parser.log tests/logs/ 2>/dev/null || true
mv telegram_hidden_edit_parser.log tests/logs/ 2>/dev/null || true
mv telegram_parser.log tests/logs/ 2>/dev/null || true
mv telegram_sidebar_parser.log tests/logs/ 2>/dev/null || true

echo "Moving session files..."
mv session.session tests/sessions/ 2>/dev/null || true
mv temp_session.session tests/sessions/ 2>/dev/null || true
mv admin_check_session.session tests/sessions/ 2>/dev/null || true
mv admin_parser_session.session tests/sessions/ 2>/dev/null || true
mv bot_session.session tests/sessions/ 2>/dev/null || true
mv check_specific.session tests/sessions/ 2>/dev/null || true
mv find_private.session tests/sessions/ 2>/dev/null || true
mv manual_test.session tests/sessions/ 2>/dev/null || true
mv monitoring_session.session tests/sessions/ 2>/dev/null || true
mv parser_session.session tests/sessions/ 2>/dev/null || true
mv telegram_session.session tests/sessions/ 2>/dev/null || true
mv test_session.session tests/sessions/ 2>/dev/null || true

echo "Moving result files..."
mv parse_results_20250903_203817.json tests/results/ 2>/dev/null || true
mv telegram_dom_analysis_20250914_175612.json tests/results/ 2>/dev/null || true
mv telegram_dom_analysis_20250915_200859.json tests/results/ 2>/dev/null || true
mv telegram_parse_20250930_204834.json tests/results/ 2>/dev/null || true

echo "Moving screenshot directories..."
mv python_backend/debug_screenshots tests/screenshots/ 2>/dev/null || true
mv python_backend/detailed_results tests/results/ 2>/dev/null || true
mv python_backend/dom_snapshots tests/results/ 2>/dev/null || true
mv python_backend/final_results tests/results/ 2>/dev/null || true
mv python_backend/fixed_results tests/results/ 2>/dev/null || true
mv python_backend/hidden_edit_results tests/results/ 2>/dev/null || true
mv python_backend/invite_analysis_results tests/results/ 2>/dev/null || true
mv python_backend/parsing_results tests/results/ 2>/dev/null || true
mv python_backend/sidebar_results tests/results/ 2>/dev/null || true

echo "Moving script files..."
mv admin_bot.py tests/scripts/ 2>/dev/null || true
mv assign_users_to_links.py tests/scripts/ 2>/dev/null || true
mv check_admin_rights.py tests/scripts/ 2>/dev/null || true
mv check_avatars.py tests/scripts/ 2>/dev/null || true
mv check_sync_results.py tests/scripts/ 2>/dev/null || true
mv combined_parser.py tests/scripts/ 2>/dev/null || true
mv create_test_invite.py tests/scripts/ 2>/dev/null || true
mv create_test_link.py tests/scripts/ 2>/dev/null || true
mv database_migration.py tests/scripts/ 2>/dev/null || true
mv debug_invite_fields.py tests/scripts/ 2>/dev/null || true
mv diagnostic_script.py tests/scripts/ 2>/dev/null || true
mv fast_demo.py tests/scripts/ 2>/dev/null || true
mv filter_real_links.py tests/scripts/ 2>/dev/null || true
mv find_my_channels.py tests/scripts/ 2>/dev/null || true
mv find_private_channel.py tests/scripts/ 2>/dev/null || true
mv fix_bot_user_id.py tests/scripts/ 2>/dev/null || true
mv fix_config_issue.py tests/scripts/ 2>/dev/null || true
mv fix_creator_ids.py tests/scripts/ 2>/dev/null || true
mv fix_database_structure.py tests/scripts/ 2>/dev/null || true
mv fix_database_types.py tests/scripts/ 2>/dev/null || true
mv fixed_invite_parser.py tests/scripts/ 2>/dev/null || true
mv full_monitoring_system.py tests/scripts/ 2>/dev/null || true
mv get_all_admins_links.py tests/scripts/ 2>/dev/null || true
mv get_userbot_id.py tests/scripts/ 2>/dev/null || true
mv href.py tests/scripts/ 2>/dev/null || true
mv improved_web_parser.py tests/scripts/ 2>/dev/null || true
mv manual_invite_test.py tests/scripts/ 2>/dev/null || true
mv parse_invite_users.py tests/scripts/ 2>/dev/null || true
mv parse_real_users.py tests/scripts/ 2>/dev/null || true
mv quick_assign_users.py tests/scripts/ 2>/dev/null || true
mv real_telegram_parser.py tests/scripts/ 2>/dev/null || true
mv safe_sync.py tests/scripts/ 2>/dev/null || true
mv show_all_links.py tests/scripts/ 2>/dev/null || true
mv simple_new_link_test.py tests/scripts/ 2>/dev/null || true
mv telegram_parser_optimized.py tests/scripts/ 2>/dev/null || true
mv telegram_sync.py tests/scripts/ 2>/dev/null || true
mv test_collection.py tests/scripts/ 2>/dev/null || true
mv test_members_parsing.py tests/scripts/ 2>/dev/null || true
mv ultimate_parser.py tests/scripts/ 2>/dev/null || true
mv update_database.py tests/scripts/ 2>/dev/null || true
mv web_invite_parser.py tests/scripts/ 2>/dev/null || true

echo "Moving data files..."
mv admin_channels.json tests/data/ 2>/dev/null || true
mv bot_user_id.txt tests/data/ 2>/dev/null || true
mv browser_cookies.json tests/data/ 2>/dev/null || true
mv current_selectors.json tests/data/ 2>/dev/null || true
mv invite_analytics.db tests/data/ 2>/dev/null || true
mv telegram_analytics.db tests/data/ 2>/dev/null || true
mv telegram_dom.html tests/data/ 2>/dev/null || true
mv For_Bot.docx tests/data/ 2>/dev/null || true

echo "Organization complete!"
