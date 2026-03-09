import time
from engine import LandPlotExpert, PlotSpecs

def ask(question, options):
    print(f"\n{question}")
    for index, option in enumerate(options, start=1):
        print(f"{index}) {option['label']}")
    while True:
        ans = input("Ваш выбор: ").strip()
        if ans.isdigit():
            index = int(ans) - 1
            if 0 <= index < len(options):
                return options[index]["value"]
        print(f"Ошибка. Введите число от 1 до {len(options)}.")

def start_expert_system():
    print("=== ЭКСПЕРТНАЯ СИСТЕМА ОЦЕНКИ ЗЕМЕЛЬНОГО УЧАСТКА ===")
    print("Ответьте на вопросы, и система предложит оптимальный сценарий использования участка.\n")

    answers = {}

    answers['q_category'] = ask("Категория земель", [
        {"label": "ИЖС", "value": "izhs"},
        {"label": "СНТ", "value": "snt"},
        {"label": "ЛПХ", "value": "lph"},
    ])
    answers['q_zouit'] = ask("Охранные зоны / ЗОУИТ", [
        {"label": "Нет", "value": "no"},
        {"label": "Да", "value": "yes"},
    ])

    answers['q_gas'] = ask("Магистральный газ", [
        {"label": "Да", "value": "yes"},
        {"label": "Нет", "value": "no"},
    ])
    answers['q_elec'] = ask("Электричество 15 кВт+", [
        {"label": "Да", "value": "yes"},
        {"label": "Нет", "value": "no"},
    ])
    answers['q_road'] = ask("Подъездные пути", [
        {"label": "Асфальт", "value": "asphalt"},
        {"label": "Грунт", "value": "ground"},
    ])
    answers['q_internet'] = ask("Качество сотовой связи", [
        {"label": "4G", "value": "4g"},
        {"label": "Глухая зона", "value": "dead"},
    ])

    answers['q_relief'] = ask("Рельеф участка", [
        {"label": "Ровный", "value": "flat"},
        {"label": "Уклон", "value": "slope"},
    ])
    answers['q_water'] = ask("Уровень грунтовых вод", [
        {"label": "Сухо", "value": "dry"},
        {"label": "Болото", "value": "swamp"},
    ])
    answers['q_area'] = ask("Площадь участка", [
        {"label": "< 6 соток", "value": "small"},
        {"label": "6-15 соток", "value": "medium"},
        {"label": "> 15 соток", "value": "large"},
    ])
    answers['q_shape'] = ask("Форма участка", [
        {"label": "Квадратный", "value": "square"},
        {"label": "Узкий", "value": "narrow"},
    ])

    answers['q_distance'] = ask("Удаленность от города", [
        {"label": "Близко", "value": "close"},
        {"label": "Далеко", "value": "far"},
    ])
    answers['q_eco'] = ask("Окружение / соседи", [
        {"label": "Лес", "value": "forest"},
        {"label": "Плотная застройка", "value": "built"},
    ])
    answers['q_social'] = ask("Школы, аптеки, магазины", [
        {"label": "Рядом", "value": "near"},
        {"label": "Далеко", "value": "far"},
    ])
    answers['q_transport'] = ask("Общественный транспорт", [
        {"label": "Ж/Д станция или маршрут", "value": "station"},
        {"label": "Нет", "value": "none"},
    ])

    print("\n" + "*"*50)
    print("ЗАПУСК ДВИЖКА ЛОГИЧЕСКОГО ВЫВОДА...")
    print("*"*50 + "\n")
    time.sleep(1)

    engine = LandPlotExpert()
    engine.reset()
    engine.declare(PlotSpecs(**answers))
    engine.run()
    engine.get_final_recommendation()

    print("=" * 56)
    print("КАТЕГОРИАЛЬНАЯ ОЦЕНКА")
    print("=" * 56)
    for category in engine.category_results.values():
        print(f"- {category.title}: {category.level}")
        print(f"  {category.summary}")

    if engine.recommendations:
        print("\n" + "=" * 56)
        print("РЕКОМЕНДАЦИИ")
        print("=" * 56)
        for index, recommendation in enumerate(engine.recommendations, start=1):
            print(f"\n{index}. {recommendation['label']} ({recommendation['score']} баллов)")
            print(recommendation['reason'])
    else:
        print("\n[ ОШИБКА ] Система не смогла подобрать сценарий использования участка.")

if __name__ == "__main__":
    start_expert_system()
