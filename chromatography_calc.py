import streamlit as st
import math

# 页面配置
st.set_page_config(page_title="柱层析 SOP 生成器", page_icon="🧪", layout="centered")

st.title("🧪 柱层析参数与 SOP 自动化工具")
st.markdown("基于智能柱体积 (CV) 与安全预警的实战计算器")

# ==========================================
# 侧边栏：1. 硬件与载量设定
# ==========================================
with st.sidebar:
    st.header("1. 硬件与样品设定")
    m_sample = st.number_input("粗产品质量 (g)", min_value=0.1, value=10.0, step=0.5)
    
    id_mm = st.number_input("层析柱内径 (mm)", min_value=10.0, value=54.4, step=1.0)
    h_mm = st.number_input("层析柱总高度 (mm)", min_value=50.0, value=254.0, step=10.0)
    
    # 隐藏的高级参数：可微调硅胶比例
    target_ratio = st.slider("目标硅胶/样品比 (默认推荐 15:1)", min_value=5, max_value=50, value=15, step=1)

    st.markdown("---")
    with st.expander("高级物性参数"):
        rho_bulk = st.number_input("硅胶表观密度 (g/mL)", value=0.50, step=0.01)
        rho_true = st.number_input("硅胶骨架密度 (g/mL)", value=2.20, step=0.1)

# ==========================================
# 核心计算逻辑：物理尺寸与硅胶智能推算
# ==========================================
id_cm = id_mm / 10.0
h_cm = h_mm / 10.0
area = math.pi * (id_cm / 2)**2

# 计算柱子最大安全容量 (预留 40% 空间给海沙、拌样层和溶剂液压)
safe_bed_height = h_cm * 0.6  
max_safe_silica = (safe_bed_height * area) * rho_bulk

# 智能判断硅胶用量
optimal_silica = m_sample * target_ratio
warning_msg = None

if optimal_silica > max_safe_silica:
    # 触发防爆柱保护
    m_silica = max_safe_silica
    ratio_actual = m_silica / m_sample
    warning_msg = f"⚠️ 警告：按 {target_ratio}:1 计算需要 {optimal_silica:.1f}g 硅胶，但这根柱子装不下！已自动限制为最大安全装载量 **{m_silica:.1f}g** (此时硅胶比降为 {ratio_actual:.1f}:1)。"
else:
    # 正常装载
    m_silica = optimal_silica
    ratio_actual = target_ratio

# 计算 CV 和实际床高
v_bulk = m_silica / rho_bulk
bed_height = v_bulk / area
v_skeleton = m_silica / rho_true
cv = v_bulk - v_skeleton

# 洗脱预算理论值
vol_stage1_total = 4.0 * cv
vol_stage1_dead = 1.3 * cv
vol_stage2_total = 4.5 * cv
vol_stage2_dead = 0.65 * cv

# ==========================================
# 侧边栏：2. 溶剂极性与自定义配液
# ==========================================
with st.sidebar:
    st.header("2. 溶剂配比与配制体积")
    st.markdown("程序已算出理论所需体积，你可以手动修改为好量取的整数。")
    
    st.subheader("阶段一：弱极性排杂质")
    col1_a, col1_b = st.columns(2)
    ratio1_a = col1_a.number_input("第一段 A 比例", min_value=0.0, value=5.0, step=1.0)
    ratio1_b = col1_b.number_input("第一段 B 比例", min_value=0.0, value=1.0, step=0.1)
    
    default_v1 = int(vol_stage1_total * 1.15) # 默认加上15%安全余量
    user_v1_total = st.number_input("准备配制总量 (mL)", min_value=10, value=default_v1, step=50, key="v1")
    
    st.subheader("阶段二：极性阶跃冲产品")
    col2_a, col2_b = st.columns(2)
    ratio2_a = col2_a.number_input("第二段 A 比例", min_value=0.0, value=3.0, step=1.0)
    ratio2_b = col2_b.number_input("第二段 B 比例", min_value=0.0, value=1.0, step=0.1)
    
    default_v2 = int(vol_stage2_total * 1.15)
    user_v2_total = st.number_input("准备配制总量 (mL)", min_value=10, value=default_v2, step=50, key="v2")

# ==========================================
# 配液拆分计算
# ==========================================
def calc_split(total_vol, r_a, r_b):
    sum_r = max(r_a + r_b, 0.001)
    return total_vol * (r_a / sum_r), total_vol * (r_b / sum_r)

v1_a, v1_b = calc_split(user_v1_total, ratio1_a, ratio1_b)
v2_a, v2_b = calc_split(user_v2_total, ratio2_a, ratio2_b)

# ==========================================
# 主界面展示
# ==========================================
st.subheader("📊 智能柱床参数")
col1, col2, col3, col4 = st.columns(4)
col1.metric("推荐硅胶用量", f"{m_silica:.1f} g")
col2.metric("实际硅胶/样品比", f"{ratio_actual:.1f}:1")
col3.metric("预估床高 (H)", f"{bed_height:.1f} cm")
col4.metric("柱体积 (CV)", f"{cv:.0f} mL")

if warning_msg:
    st.error(warning_msg)
else:
    st.info(f"💡 当前预估床高占总柱高 ({h_cm:.1f} cm) 的 {(bed_height/h_cm)*100:.0f}%，顶部空间完全充足。")

st.markdown("---")
st.subheader("🪣 精确备液量取指南")
col_prep1, col_prep2 = st.columns(2)
with col_prep1:
    st.markdown(f"**阶段一 ({ratio1_a}:{ratio1_b}) 目标配制: `{user_v1_total:.0f} mL`**")
    st.write(f"👉 溶剂 A 量取: **`{v1_a:.0f} mL`**")
    st.write(f"👉 溶剂 B 量取: **`{v1_b:.0f} mL`**")

with col_prep2:
    st.markdown(f"**阶段二 ({ratio2_a}:{ratio2_b}) 目标配制: `{user_v2_total:.0f} mL`**")
    st.write(f"👉 溶剂 A 量取: **`{v2_a:.0f} mL`**")
    st.write(f"👉 溶剂 B 量取: **`{v2_b:.0f} mL`**")

st.markdown("---")
st.subheader("📝 实战洗脱与切管 SOP")

# 阶段 1
st.markdown(f"### 🔹 第一阶段：弱极性排杂质 (理论消耗约 `{vol_stage1_total:.0f} mL`)")
st.success(f"**1. 宏观直排（死体积）：** 前 `{vol_stage1_dead:.0f} mL` 极大概率无暗斑，用大烧杯直接接取并废弃。")
st.warning(f"**2. 靶向切管：** 排废后换试管/小烧杯，点板直到杂质完全走完。确认无点后，立刻将柱面液位压低至海沙表面，准备切换。")

# 阶段 2
st.markdown(f"### 🔸 第二阶段：极性阶跃冲产品 (理论消耗约 `{vol_stage2_total:.0f} mL`)")
st.success(f"**1. 换液死区直排：** 加入新溶剂后的前 `{vol_stage2_dead:.0f} mL` 仍是柱内残留混合液，用大烧杯接取排开。")
st.warning(f"**2. 高频收集：** 死区结束后立刻换回试管，目标产物预计在此阶段开始集中井喷。")

import streamlit.components.v1 as components

st.markdown("---")
col_print, col_empty = st.columns([1, 3])

with col_print:
    if st.button("🖨️ 打印 / 导出 PDF SOP", use_container_width=True):
        components.html(
            """
            <script>
                window.parent.print();
            </script>
            """,
            height=0
        )