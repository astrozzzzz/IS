import streamlit as st
from engine import LandPlotExpert, PlotSpecs

st.set_page_config(
    page_title="Экспертная система оценки земельного участка",
    layout="centered",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    .stForm > div {
        padding: 1rem;
    }
    h1, h2, h3 {
        font-family: 'Inter', sans-serif;
        font-weight: 600;
        color: #1E293B;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.1rem;
    }
</style>
""", unsafe_allow_html=True)

st.title("Экспертная система оценки земельного участка")
st.markdown(
    "Ответьте на вопросы по участку. Система агрегирует юридический статус, инфраструктуру, "
    "физический потенциал и локацию, после чего предложит наиболее подходящий сценарий использования."
)

st.divider()

with st.form("expert_form", border=True):
    st.subheader("1. Юридический статус")
    col1, col2 = st.columns(2)
    with col1:
        q_category = st.radio("Категория земли", ["ИЖС", "СНТ", "ЛПХ"], horizontal=True)
    with col2:
        q_zouit = st.radio("Есть охранные зоны / ЗОУИТ?", ["Нет", "Да"], horizontal=True)

    st.subheader("2. Инфраструктура")
    col3, col4 = st.columns(2)
    with col3:
        q_gas = st.radio("Магистральный газ", ["Да", "Нет"], horizontal=True)
    with col4:
        q_elec = st.radio("Электричество 15 кВт+", ["Да", "Нет"], horizontal=True)

    col5, col6 = st.columns(2)
    with col5:
        q_road = st.radio("Подъездные пути", ["Асфальт", "Грунт"], horizontal=True)
    with col6:
        q_internet = st.radio("Качество сотовой связи", ["4G", "Глухая зона"], horizontal=True)

    st.subheader("3. Физические характеристики")
    col7, col8 = st.columns(2)
    with col7:
        q_relief = st.radio("Рельеф участка", ["Ровный", "Уклон"], horizontal=True)
    with col8:
        q_water = st.radio("Уровень грунтовых вод", ["Сухо", "Болото"], horizontal=True)

    col9, col10 = st.columns(2)
    with col9:
        q_area = st.radio("Площадь участка", ["< 6 соток", "6-15 соток", "> 15 соток"], horizontal=True)
    with col10:
        q_shape = st.radio("Форма участка", ["Квадратный", "Узкий"], horizontal=True)

    st.subheader("4. Локация и окружение")
    col11, col12 = st.columns(2)
    with col11:
        q_distance = st.radio("Удаленность от города", ["Близко", "Далеко"], horizontal=True)
    with col12:
        q_eco = st.radio("Окружение / соседи", ["Лес", "Плотная застройка"], horizontal=True)

    col13, col14 = st.columns(2)
    with col13:
        q_social = st.radio("Школы, аптеки, магазины", ["Рядом", "Далеко"], horizontal=True)
    with col14:
        q_transport = st.radio("Общественный транспорт", ["Ж/Д станция или маршрут", "Нет"], horizontal=True)

    st.write("")
    submitted = st.form_submit_button("Оценить участок", type="primary", use_container_width=True)

if submitted:
    answers = {
        'q_category': {'ИЖС': 'izhs', 'СНТ': 'snt', 'ЛПХ': 'lph'}[q_category],
        'q_zouit': 'yes' if q_zouit == 'Да' else 'no',
        'q_gas': 'yes' if q_gas == 'Да' else 'no',
        'q_elec': 'yes' if q_elec == 'Да' else 'no',
        'q_road': 'asphalt' if q_road == 'Асфальт' else 'ground',
        'q_internet': '4g' if q_internet == '4G' else 'dead',
        'q_relief': 'flat' if q_relief == 'Ровный' else 'slope',
        'q_water': 'dry' if q_water == 'Сухо' else 'swamp',
        'q_area': 'small' if q_area == '< 6 соток' else ('medium' if q_area == '6-15 соток' else 'large'),
        'q_shape': 'square' if q_shape == 'Квадратный' else 'narrow',
        'q_distance': 'close' if q_distance == 'Близко' else 'far',
        'q_eco': 'forest' if q_eco == 'Лес' else 'built',
        'q_social': 'near' if q_social == 'Рядом' else 'far',
        'q_transport': 'station' if q_transport == 'Ж/Д станция или маршрут' else 'none',
    }

    st.divider()

    with st.spinner("Анализ участка..."):
        engine = LandPlotExpert()
        engine.reset()
        engine.declare(PlotSpecs(**answers))
        engine.run()
        engine.get_final_recommendation()

    st.header("Результаты анализа")

    if engine.recommendations:
        top_recommendation = engine.recommendations[0]
        st.success(f"Основной сценарий: {top_recommendation['label']}")
        st.caption("Балльная модель ниже является первой формализацией твоей диаграммы и может быть легко донастроена по весам.")

        st.subheader("Категории оценки")
        category_columns = st.columns(2)
        category_items = list(engine.category_results.values())
        for index, category in enumerate(category_items):
            with category_columns[index % 2]:
                st.metric(category.title, category.level)
                st.write(category.summary)

        st.subheader("Топ рекомендаций")
        for idx, rec in enumerate(engine.recommendations, start=1):
            st.markdown(f"### Вариант {idx}: {rec['label']}")
            with st.expander("Обоснование", expanded=idx == 1):
                st.info(rec['reason'])

        with st.expander("Журнал логических выводов"):
            for log in engine.logs:
                st.write(f"- {log}")
    else:
        st.error("Система не смогла построить рекомендацию. Проверьте исходные параметры участка.")
