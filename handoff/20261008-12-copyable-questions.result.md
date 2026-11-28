# 12-fix1 Result

## Completed Changes
1. **styles.css**:
   - Changed \.option-item, .option-btn\ to \user-select: text\ and \-webkit-user-select: text\.
   - Added a new rule for \#questionPrompt, #questionEnPrompt, .option-item .opt-text, #explanationBox, .explanation-box, .mistake-detailed-box, .detailed-box-body\ to have \user-select: text\ and \-webkit-user-select: text\.
2. **script.js**:
   - Modified \stripHtml()\ to avoid using \innerHTML\. It now replaces \<br>\ tags with newlines and then uses regex \/<[^>]*>/g\ to remove other HTML tags.
   - Removed the duplicate \Y\ hotkey binding, leaving only one instance in the global keydown event listener.
3. Updated version and synced to static dist by running \python scripts/update_all_stores.py\.

## Test Results
- \
ode --check script.js\ passed.
- \
ode --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs\ passed.
- \python handoff/check_08_assets.py\ passed.
- \python scripts/update_all_stores.py --check\ passed.
