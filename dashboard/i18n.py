"""Paired UI copy. Stable SQL field names and exported files stay language-neutral."""

PAGES = {
    "quality": ("事件覆盖与质量", "Event quality"),
    "paths": ("观察到的购买路径", "Purchase paths"),
    "devices": ("设备辅助比较", "Device comparison"),
}
COHORTS = {
    "all": ("全部会话", "All sessions"),
    "touch": ("涉及异常日期", "Touching flagged dates"),
    "not_touch": ("未涉及异常日期", "Outside flagged dates"),
}
DEVICES = {
    "desktop": ("电脑", "Desktop"),
    "mobile": ("手机", "Mobile"),
    "tablet": ("平板", "Tablet"),
}
CLASSES = {
    "strict_complete": ("严格顺序完整", "Strict sequence"),
    "tie_only": ("仅同刻兼容", "Only with ties"),
    "all_present_not_ordered": ("四阶段齐全但顺序不符", "All stages, wrong order"),
    "missing_prerequisite": ("缺少前置阶段", "Missing prior stages"),
}
RULES = {
    "strict": ("严格顺序", "Strict order"),
    "upper": ("允许同刻", "Allow timestamp ties"),
}
# Column order, concise labels and widths for the 3-row comparison.
GROUP_HEADERS = {
    "scope": (("会话组", "Session group"), 177),
    "incomplete_purchase_path_rate": (("不完整占比", "Incomplete %"), 110),
    "sessions": (("会话数", "Sessions"), 83),
    "purchase_sessions": (("购买会话", "With purchase"), 113),
    "purchase_record_rate": (("购买记录率", "Buy %"), 77),
    "strict_purchase": (("严格路径", "Strict"), 72),
    "upper_purchase": (("允许同刻", "With ties"), 85),
    "purchase_outside_strict": (("不完整数", "Incomplete"), 99),
}
COLUMNS = {
    "observed_date": ("日期", "Date"),
    "event_rows": ("全部事件", "Total events"),
    "view_events": ("浏览商品", "Item views"),
    "cart_events": ("加购", "Add to cart"),
    "checkout_events": ("开始结算", "Checkout starts"),
    "purchase_events": ("购买", "Purchases"),
    "unusable_transaction_events": ("交易编号不可用", "Unusable transaction ID"),
    "unidentifiable_events": ("会话不可识别", "Unidentified session"),
    "missing_value_events": ("购买金额缺失", "Missing purchase value"),
    "has_records": ("有事件记录", "Has records"),
    "flagged": ("固定标记", "Flagged"),
    "scope": ("会话组", "Session group"),
    "sessions": ("会话数", "Sessions"),
    "purchase_sessions": ("购买会话", "Purchase sessions"),
    "purchase_record_rate": ("购买记录会话率", "Purchase session rate"),
    "strict_purchase": ("严格完整路径", "Strict paths"),
    "upper_purchase": ("含同刻兼容路径", "Paths allowing ties"),
    "purchase_outside_strict": ("路径不完整购买会话", "Incomplete purchase sessions"),
    "incomplete_purchase_path_rate": ("不完整占购买会话", "Incomplete share"),
    "device_group": ("设备", "Device"),
    "device": ("设备", "Device"),
    "touches_flagged": ("涉及标记日的会话", "Touching flagged dates"),
    "sessions_with_ties": ("有同刻阶段的会话", "Sessions with ties"),
    "week_start": ("周起始日", "Week of"),
    "touches_flagged_date": ("涉及标记日", "Touches flagged dates"),
    "selected_calendar_days": ("选中天数", "Selected days"),
    "partial_week": ("非完整周", "Partial week"),
    "first_date": ("首次观察日", "First observed"),
    "last_date": ("末次观察日", "Last observed"),
    "purchase_path_class": ("路径类型", "Path evidence"),
    "presence_vacp": ("阶段记录 VACP", "Stages VACP"),
    "has_funnel_tie": ("存在同刻阶段", "Tied stages"),
    "event_count": ("事件数", "Events"),
    "strict_view_time": ("严格路径 · 浏览时间", "Strict view time"),
    "strict_cart_time": ("严格路径 · 加购时间", "Strict cart time"),
    "strict_checkout_time": ("严格路径 · 结算时间", "Strict checkout time"),
    "strict_purchase_time": ("严格路径 · 购买时间", "Strict purchase time"),
    "full_24h": ("完整 24 小时", "Full 24 hours"),
    "near_start": ("靠近样本开始", "Near start"),
    "ambiguous_anchor": ("锚点会话不唯一", "Ambiguous anchor"),
    "checkout_users": ("结算伪用户", "Checkout pseudo-users"),
    "recorded_purchase_users": ("后续购买伪用户", "With later purchase"),
    "other_session_purchase_users": ("其他会话购买伪用户", "Purchase in another session"),
    "stage": ("阶段", "Stage"),
    "present": ("独立出现会话", "Any occurrence"),
    "strict": ("严格路径会话", "Strict sequence"),
    "upper": ("含同刻兼容会话", "Allowing ties"),
    "rule": ("口径", "Rule"),
    "step": ("步骤", "Step"),
    "numerator": ("分子", "Numerator"),
    "denominator": ("分母", "Denominator"),
    "continuation": ("观察到的继续率", "Continuation"),
}
COPY = {
    "title": ("购买路径诊断", "Purchase journey"),
    "eyebrow": ("GA4　/　电商分析", "GA4   /   ECOMMERCE ANALYTICS"),
    "filters": ("筛选条件", "Filters"),
    "source": ("本地 DuckDB　·　固定口径 V2", "Local DuckDB   ·   Protocol v2"),
    "page": ("查看内容", "View"),
    "period": ("日期范围", "Date range"),
    "devices": ("设备", "Devices"),
    "choose": ("请选择设备", "Choose devices"),
    "all_devices": ("全部设备", "All devices"),
    "dates": ("固定标记日", "Flagged dates"),
    "ranges": ("2020 年 11 月 2–15 日、21–24 日", "Nov 2–15 and 21–24, 2020"),
    "flag_help": (
        "18 天的标记不随筛选改变。未标记的日期也可能有数据缺口。",
        "The 18 flags stay fixed across filters. Other dates can also have gaps.",
    ),
    "scope_note": (
        "本地运行 DuckDB 和 Streamlit。收入、客单价、品类和会话渠道归因超出本次分析范围。",
        "Runs locally with DuckDB and Streamlit. Revenue, order value, product categories and channel attribution are out of scope.",
    ),
    "source_note": (
        "第三方 GA4 扁平化副本，未与 Google 原表逐行核对。未记录购买无法证明真实流失，数据异常也不能直接归因于埋点故障。",
        "Third-party GA4 extract, unverified against the original Google tables. Missing purchases do not establish abandonment. Gaps alone cannot confirm a tracking failure.",
    ),
    "no_db": (
        "本地数据库尚未构建。请在项目根目录运行 `python scripts/setup_local.py`，Windows 也可双击 `Setup.cmd`。",
        "Local database unavailable. Run `python scripts/setup_local.py` from the project root or open `Setup.cmd` on Windows.",
    ),
    "date_error": ("请选择完整的开始和结束日期。", "Choose both a start date and an end date."),
    "device_error": ("请至少选择一种设备。空选择不会自动恢复全部设备。", "Choose at least one device. An empty selection remains empty."),
    "by_event": (
        "按事件发生日期筛选。每条记录计一次事件，同一人或订单可能有多条记录。",
        "Filtered by event date. Counts represent event records. People and orders can appear more than once.",
    ),
    "events": ("事件记录", "Events"),
    "covered": ("有记录的日期", "Days with data"),
    "marked": ("选中固定异常日期", "Flagged days"),
    "buys": ("购买事件记录", "Purchase events"),
    "coverage": ("每日事件覆盖", "Daily event coverage"),
    "legend": (
        "橙色标记固定异常日，灰色标记无事件记录日。四图纵轴独立，保留零值和缺失，不补齐、不平滑。",
        "Amber marks flagged dates. Gray marks dates without records. Each chart has its own scale. Zeros and gaps are preserved.",
    ),
    "missing": ("无记录", "No records"),
    "yes": ("是", "Yes"),
    "no": ("否", "No"),
    "flag_details": ("固定异常日期明细", "Flagged dates"),
    "no_flags": ("当前日期范围没有固定异常日期。", "No flagged dates in this range."),
    "no_coverage": (
        "当前设备在所选标记日没有事件记录，无法判断加购或购买数量。",
        "No event records for the selected devices on flagged dates. Cart and purchase counts are unknown.",
    ),
    "flag_summary": (
        "所选 {n} 个标记日中，{covered} 天有记录，{missing} 天缺少记录。有记录日期合计加购 {carts} 次，结算 {checkouts} 次，购买 {purchases} 次。缺失日期不计为零，记录缺口不能证明用户放弃购买。",
        "Of {n} flagged days, {covered} have records and {missing} lack data. Observed days contain {carts} cart events, {checkouts} checkout starts and {purchases} purchase events. Gaps are left unknown and cannot establish abandonment.",
    ),
    "details": ("按日期和设备查看事件明细", "Daily records by device"),
    "daily_download": ("导出当前每日覆盖", "Download daily coverage"),
    "session_quality": ("会话与交易质量", "Session and transaction quality"),
    "counts_note": (
        "以下按会话首次观察日期筛选。会话数仅作质量背景，不与上方事件数直接相除。",
        "These counts use each session’s first observed date. Keep the session and event denominators separate.",
    ),
    "issues": (
        "无 session_start 的会话有 {none} 个，多个 session_start 有 {multiple} 个，跨日有 {cross} 个，跨度超过 24 小时有 {long} 个。均保留。",
        "Kept {none} sessions with no session_start, {multiple} with several starts, {cross} spanning dates and {long} lasting over 24 hours.",
    ),
    "revenue": (
        "交易编号缺失或冲突，专用收入字段不全，收入拆解暂停。无 refund 记录无法排除实际退款。",
        "Missing or conflicting transaction IDs and incomplete revenue fields prevent a revenue breakdown. Refunds may have occurred without a refund record.",
    ),
    "by_session": (
        "按会话首次观察日期筛选。先用完整历史构建路径，任一事件落在固定 18 天中即标记该会话。",
        "Filtered by first observed session date. Paths use full session histories. A single event on one of the 18 flagged dates marks the entire session.",
    ),
    "cohorts": ("三组固定对照", "Session groups"),
    "groups_note": (
        "不完整占比以购买会话为分母，购买记录率以全部所选会话为分母。两组都可能存在记录缺口，组间差异无法推断埋点故障的因果影响。",
        "Incomplete % uses purchase sessions. Buy % uses all sessions in each row. Both groups may have gaps. Differences cannot establish a causal effect of tracking issues.",
    ),
    "cohort": ("明细会话组", "Session group for details"),
    "no_rows": (
        "当前日期、设备和会话组没有样本。指标保持为空，不填成 0% 或恢复全部样本。",
        "No sessions match these dates, devices and group. Metrics stay empty. Adjust a filter to see data.",
    ),
    "strict_rate": ("严格完整路径 / 浏览会话", "Strict / view sessions"),
    "incomplete": ("路径不完整 / 购买会话", "Incomplete path share"),
    "sessions_unit": ("{n} / {d} 个会话", "{n} / {d} sessions"),
    "evidence": ("购买会话的四种路径证据", "Purchase sessions by path evidence"),
    "rule": ("时间戳规则", "Timestamp rule"),
    "strict_count": (
        "**{count}** 个严格完整路径。每个后续阶段的时间戳必须更晚。同一阶段出现多次时，可以匹配之后的有效记录。",
        "**{count}** strict paths. Each stage must occur later than the preceding one. A later repeat can complete the sequence.",
    ),
    "upper_count": (
        "**{count}** 个兼容路径，含 **{ties}** 个仅允许同刻时才兼容的会话。相同时间戳无法证明先后顺序。",
        "**{count}** compatible paths, including **{ties}** that require tied timestamps. The actual order of tied events remains unknown.",
    ),
    "ordering_note": (
        "严格顺序为主口径，允许同刻仅用于敏感性分析。上方指标和四类证据保持不变。兼容计数只表示记录顺序的可能上界，不是置信区间。未按文件行号或事件名称强排。",
        "Strict order defines the headline metrics and four classes. Allowing ties gives a possible upper count for recorded sequences only. It gives no confidence interval or bounds on actual behavior. File position and event names never break ties.",
    ),
    "stages": ("独立出现与有序路径", "Stage presence and ordered paths"),
    "step_rates": ("阶段继续率及分子、分母", "Step continuation with denominators"),
    "step_note": (
        "分母随口径变化。两套继续率不构成上下界，也不能解释为真实流失率。",
        "Denominators change with the rule. These rates cannot bound one another or establish actual abandonment.",
    ),
    "examples": ("购买会话示例（前 100 条，不展示用户标识）", "Purchase session examples · First 100, no user IDs"),
    "example_help": (
        "VACP 依次表示浏览、加购、结算、购买。1 表示出现，不要求顺序。",
        "VACP represents view, cart, checkout and purchase. A 1 marks an observed stage regardless of order.",
    ),
    "followup": ("24 小时后续购买 · 独立的伪用户观察", "24-hour follow-up by pseudo-user"),
    "anchor": (
        "按伪用户首次可识别结算的锚点日期筛选。沿用设备筛选，独立于会话组。先建立完整的后续观察，再筛选锚点，单列不足 24 小时的观察。",
        "Uses each pseudo-user’s first identifiable checkout date and the selected devices, independently of the session group. Follow-up is built before filtering. Short observation windows are separate.",
    ),
    "followup_note": (
        "完整观察不代表埋点完整。跨会话购买无法证明属于同一购物车，且可能与同会话购买重叠，不能称为挽回客户。",
        "Complete follow-up does not guarantee complete tracking. Purchases in another session may overlap with same-session purchases and cannot establish the same cart or customer recovery.",
    ),
    "by_device": ("设备记录与路径质量", "Recorded purchases by device"),
    "device_note": (
        "仅作描述性比较。样本覆盖、时间构成和记录质量都可能影响比例，无法据此判断界面优劣、显著性或因果影响。",
        "Descriptive comparison only. Coverage, timing and measurement can affect rates. These data cannot establish UX rankings, significance or causality.",
    ),
    "weekly": ("周与设备明细", "Weekly records by device"),
    "weekly_title": ("每周购买会话数", "Purchase sessions per week"),
    "week_legend": (
        "星号标记筛选范围未覆盖全周的日期。每根柱表示所选会话组内一个设备的购买会话数。明细表保留标记日分组。",
        "An asterisk marks an incomplete calendar week. Each bar counts purchase sessions for one device in the selected group. The table retains the flag breakdown.",
    ),
    "week_note": (
        "按会话首次观察日期归周，周一开始。2020-10-26 所属周仅观察到 11 月 1 日，筛选边缘周也可能不完整。涉及标记日的记录需单独解读。",
        "Weeks start Monday and use first observed session dates. Only Nov 1 is observed in the week of Oct 26, 2020. Edge weeks can be partial. Interpret flagged records separately.",
    ),
    "session_download": ("导出当前日期与设备下的全部固定对照", "Download all groups for selected dates and devices"),
    "limits": ("口径、数据来源与限制", "Definitions, data source and limits"),
    "limits_text": (
        """- 伪用户与真实人数可能不同。会话联合键不等同于购物车，路径也不要求同一 SKU。
- 先构建完整路径，再筛选。保留异常日期，不补造事件，不事后调整窗口。
- 样本首尾可能截断会话。无 session_start 和跨度异常的会话均保留。
- 缺少原始参数、专用收入和币种等字段。无法分离真实未购买与记录缺失。
- 来源固定提交 `41c4ee829b7c18cdb52810686768edfa035a42e0`。本地文件经过哈希核验，原表完整性未核验。
- 看板在本机运行。公开仓库提供代码和汇总结果，不包含原始事件或数据库。""",
        """- Pseudo-users may differ from people. A composite session key cannot identify a cart. Paths can span different SKUs.
- Paths are built before filtering. Flagged dates are retained. No events are imputed and the observation windows remain fixed.
- The sample edges may truncate sessions. Sessions lacking session_start and those with unusual durations remain included.
- Raw parameters, dedicated revenue and currency fields are incomplete. A missing purchase can reflect non-purchase or missing records.
- Source commit `41c4ee829b7c18cdb52810686768edfa035a42e0`. The local files were hash-checked. Equivalence to the original Google tables is unverified.
- The app runs locally. The public repository contains code and aggregate results. Raw events and the database stay local.""",
    ),
    "footer": ("筛选只改变观察范围，固定口径保持不变。", "Filters change the sample. Metric definitions stay fixed."),
}


def labels(mapping, lang):
    """Keep one order for graphs, controls and tables in both locales."""
    index = 1 if lang == "en" else 0
    return {key: pair[index] for key, pair in mapping.items()}
