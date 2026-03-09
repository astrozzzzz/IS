from dataclasses import dataclass


PERMANENT_HOME = "ПМЖ / Капитальный дом"
SEASONAL_DACHA = "Дача / Сезонный отдых"
FARM_LPH = "Фермерское хозяйство / ЛПХ"
COMMERCIAL = "Коммерция / Инвестиция"
REJECT = "Неликвид / Отказ от покупки"


@dataclass
class CategoryResult:
    title: str
    level: str
    summary: str


class PlotSpecs(dict):
    """Контейнер для ответов пользователя."""


ProjectSpecs = PlotSpecs


class LandPlotExpert:
    def __init__(self):
        self.reset()

    def reset(self):
        self.answers = {}
        self.logs = []
        self.recommendations = []
        self.category_results = {}
        self.derived = {}
        self.critical_stop = None
        self.scores = {
            PERMANENT_HOME: 0,
            SEASONAL_DACHA: 0,
            FARM_LPH: 0,
            COMMERCIAL: 0,
            REJECT: 0,
        }
        self.reasons = {label: [] for label in self.scores}

    def declare(self, specs):
        self.answers.update(dict(specs))
        self._log("Анкета участка загружена в экспертную систему.")

    def run(self):
        if not self.answers:
            raise ValueError("Нет данных для анализа.")

        if self.answers.get("q_zouit") == "yes":
            self.critical_stop = (
                "На участке есть охранные зоны или иные ограничения ЗОУИТ. "
                "Для частного использования и перепродажи это критический стоп-фактор."
            )
            self._set_category(
                "law",
                "Юридический статус",
                "Критический запрет",
                "Ограничения по ЗОУИТ снижают ликвидность и требуют отдельной юридической проверки.",
            )
            self._add_score(REJECT, 300, self.critical_stop)
            self._build_recommendations(force_reject=True)
            return

        self._assess_legal_status()
        self._assess_infrastructure()
        self._assess_physical_potential()
        self._assess_location_and_ecology()
        self._apply_cross_rules()
        self._build_recommendations()

    def get_final_recommendation(self):
        return self.recommendations

    def _log(self, text):
        self.logs.append(text)

    def _add_score(self, label, points, reason):
        self.scores[label] += points
        self.reasons[label].append(reason)
        self._log(f"{label}: {points:+} баллов. {reason}")

    def _set_category(self, key, title, level, summary):
        self.category_results[key] = CategoryResult(title=title, level=level, summary=summary)
        self.derived[key] = level
        self._log(f"{title}: {level}. {summary}")

    def _assess_legal_status(self):
        category = self.answers.get("q_category")

        if category == "izhs":
            self._set_category(
                "law",
                "Юридический статус",
                "Сильный",
                "ИЖС лучше всего подходит под капитальное жилье и высокую ликвидность при перепродаже.",
            )
            self._add_score(PERMANENT_HOME, 40, "Категория ИЖС прямо поддерживает строительство жилого дома для постоянного проживания.")
            self._add_score(COMMERCIAL, 10, "ИЖС в хорошей локации сохраняет инвестиционную привлекательность.")
            return

        if category == "snt":
            self._set_category(
                "law",
                "Юридический статус",
                "Гибкий",
                "СНТ чаще выбирают под сезонное проживание, но при хорошей инфраструктуре возможно и ПМЖ.",
            )
            self._add_score(SEASONAL_DACHA, 40, "СНТ является естественным форматом для дачи и сезонного отдыха.")
            self._add_score(PERMANENT_HOME, 15, "При нормальных коммуникациях СНТ можно рассматривать и под постоянное проживание.")
            return

        self._set_category(
            "law",
            "Юридический статус",
            "Профильный",
            "ЛПХ сильнее всего раскрывается при хозяйственном использовании и большой площади.",
        )
        self._add_score(FARM_LPH, 45, "ЛПХ лучше всего подходит под личное подсобное или фермерское хозяйство.")
        self._add_score(PERMANENT_HOME, 10, "На ЛПХ иногда строят жилой дом, но ключевой сценарий все же хозяйственный.")

    def _assess_infrastructure(self):
        gas = self.answers.get("q_gas") == "yes"
        electricity = self.answers.get("q_elec") == "yes"
        road = self.answers.get("q_road") == "asphalt"
        internet = self.answers.get("q_internet") == "4g"

        energy_points = int(gas) + int(electricity)
        infra_points = energy_points + int(road) + int(internet)

        if infra_points >= 4:
            level = "Высокий"
            summary = "Коммуникации и доступность достаточны для комфортного круглогодичного использования участка."
            self._add_score(PERMANENT_HOME, 30, "Сильная инфраструктура поддерживает круглогодичное проживание без крупных вложений.")
            self._add_score(COMMERCIAL, 25, "Хорошие коммуникации повышают ликвидность и инвестиционный потенциал.")
            self._add_score(SEASONAL_DACHA, 10, "Для дачи развитая инфраструктура также является плюсом.")
        elif infra_points >= 2:
            level = "Средний"
            summary = "Базовая инфраструктура есть, но часть удобств придется улучшать или компенсировать."
            self._add_score(SEASONAL_DACHA, 20, "Для сезонного использования средней инфраструктуры обычно достаточно.")
            self._add_score(PERMANENT_HOME, 15, "ПМЖ возможно, но потребуются дополнительные вложения в инженерку.")
            self._add_score(FARM_LPH, 10, "Для хозяйства средний уровень инфраструктуры приемлем.")
            self._add_score(COMMERCIAL, 10, "Объект можно рассматривать как инвестиционный, но не как премиальный.")
        else:
            level = "Низкий"
            summary = "Коммуникаций и транспортной доступности мало, участок слаб для комфортного проживания."
            self._add_score(SEASONAL_DACHA, 15, "Слабую инфраструктуру чаще всего терпят только в формате дачи.")
            self._add_score(FARM_LPH, 15, "Для хозяйственного использования низкая инфраструктура не всегда критична.")
            self._add_score(REJECT, 20, "Недостаток коммуникаций заметно снижает ликвидность и повышает бюджет входа.")

        if not electricity:
            self._add_score(REJECT, 15, "Отсутствие электричества 15 кВт и выше резко ухудшает сценарии использования участка.")
        if gas:
            self._add_score(PERMANENT_HOME, 10, "Магистральный газ делает участок заметно удобнее для постоянного проживания.")
        if road:
            self._add_score(PERMANENT_HOME, 10, "Асфальтовый подъезд повышает комфорт и предсказуемость эксплуатации зимой.")
            self._add_score(COMMERCIAL, 10, "Хороший подъезд делает участок привлекательнее для перепродажи и инвестиций.")
        else:
            self._add_score(SEASONAL_DACHA, 10, "Грунтовый подъезд еще допустим для дачного формата.")
        if internet:
            self._add_score(PERMANENT_HOME, 5, "Стабильная связь важна для удаленной работы и повседневного проживания.")
        else:
            self._add_score(REJECT, 5, "Плохая связь дополнительно ограничивает комфорт постоянного проживания.")

        self._set_category("infra", "Уровень инфраструктуры", level, summary)

    def _assess_physical_potential(self):
        relief_flat = self.answers.get("q_relief") == "flat"
        water_dry = self.answers.get("q_water") == "dry"
        area = self.answers.get("q_area")
        shape = self.answers.get("q_shape")

        foundation_easy = relief_flat and water_dry
        physical_points = int(foundation_easy) + int(area in {"medium", "large"}) + int(shape == "square")

        if physical_points >= 3:
            level = "Высокий"
            summary = "Участок удобен для строительства: фундамент прогнозируемый, форма и размеры рабочие."
        elif physical_points >= 2:
            level = "Средний"
            summary = "Строительство возможно без критических ограничений, но часть параметров неидеальна."
        else:
            level = "Низкий"
            summary = "Физические характеристики осложняют строительство и снижают ликвидность участка."

        if foundation_easy:
            self._add_score(PERMANENT_HOME, 25, "Ровный сухой участок уменьшает стоимость фундамента и риски стройки.")
            self._add_score(COMMERCIAL, 10, "Простой фундамент повышает инвестиционную привлекательность объекта.")
        else:
            self._add_score(SEASONAL_DACHA, 10, "Сложный фундамент чаще терпят, если участок покупают под дачу, а не под капитальный проект.")
            self._add_score(REJECT, 15, "Сложный рельеф или высокий уровень грунтовых вод увеличивает бюджет и неопределенность.")

        if area == "small":
            self._add_score(SEASONAL_DACHA, 10, "Маленький участок хорошо подходит для компактной дачи.")
            self._add_score(COMMERCIAL, 15, "Небольшой участок в сильной локации может быть интересен как инвестиционный актив.")
        elif area == "medium":
            self._add_score(PERMANENT_HOME, 20, "Площадь 6-15 соток оптимальна для жилого дома и базового благоустройства.")
            self._add_score(SEASONAL_DACHA, 10, "Средний участок универсален и удобен для отдыха.")
        else:
            self._add_score(FARM_LPH, 30, "Большая площадь лучше всего раскрывает хозяйственный и фермерский сценарий.")
            self._add_score(PERMANENT_HOME, 10, "На большом участке можно разместить дом и хозяйственные постройки.")
            self._add_score(COMMERCIAL, 10, "Крупный участок интересен для последующего деления или проектного развития.")

        if shape == "square":
            self._add_score(PERMANENT_HOME, 10, "Правильная форма участка удобна для посадки дома и инженерии.")
            self._add_score(SEASONAL_DACHA, 5, "Квадратный участок проще благоустраивать.")
        else:
            self._add_score(SEASONAL_DACHA, 10, "Узкую форму проще принять в дачном сценарии, чем в капитальном проекте.")
            self._add_score(REJECT, 10, "Узкая форма ограничивает посадку дома, парковки и вспомогательных построек.")

        if not water_dry:
            self._add_score(REJECT, 20, "Высокие грунтовые воды или заболоченность критичны для капитального строительства.")

        self._set_category("physical", "Физический потенциал", level, summary)

    def _assess_location_and_ecology(self):
        social = self.answers.get("q_social") == "near"
        transport = self.answers.get("q_transport") == "station"
        close_city = self.answers.get("q_distance") == "close"
        eco_forest = self.answers.get("q_eco") == "forest"

        comfort_points = int(social) + int(transport)
        location_points = comfort_points + int(close_city)

        if location_points >= 3:
            level = "Высокий"
            summary = "Локация удобна для жизни и потенциально сильна для инвестиций благодаря близости и сервисам."
        elif location_points >= 1:
            level = "Средний"
            summary = "Локация рабочая, но часть преимуществ городской доступности отсутствует."
        else:
            level = "Низкий"
            summary = "Локация удаленная и слабо обеспеченная сервисами, поэтому подходит не всем сценариям." 

        if close_city:
            self._add_score(PERMANENT_HOME, 20, "Небольшая удаленность от города делает участок удобнее для повседневной жизни.")
            self._add_score(COMMERCIAL, 25, "Близость к городу заметно повышает инвестиционную ценность участка.")
        else:
            self._add_score(SEASONAL_DACHA, 15, "Удаленные участки чаще покупают под сезонный формат и отдых.")
            self._add_score(FARM_LPH, 15, "Удаленность от города менее критична для хозяйственного сценария.")

        if social:
            self._add_score(PERMANENT_HOME, 15, "Наличие школ, аптек и магазинов рядом поддерживает сценарий постоянного проживания.")
            self._add_score(COMMERCIAL, 10, "Социальная инфраструктура рядом делает участок проще продать в будущем.")
        else:
            self._add_score(SEASONAL_DACHA, 10, "Для дачи отсутствие сервисов рядом не всегда критично.")
            self._add_score(FARM_LPH, 10, "Хозяйственный сценарий менее чувствителен к дефициту бытовой инфраструктуры.")

        if transport:
            self._add_score(PERMANENT_HOME, 10, "Общественный транспорт повышает повседневную доступность участка.")
            self._add_score(COMMERCIAL, 10, "Транспортная доступность усиливает ликвидность объекта.")
        else:
            self._add_score(SEASONAL_DACHA, 5, "Отсутствие транспорта приемлемее для дачного формата, чем для ПМЖ.")

        if eco_forest:
            self._add_score(SEASONAL_DACHA, 20, "Лес и спокойное окружение делают участок привлекательнее для отдыха и сезонного проживания.")
            self._add_score(PERMANENT_HOME, 10, "Хорошая экология также усиливает жилой сценарий.")
        else:
            self._add_score(COMMERCIAL, 20, "Плотная застройка и сформированное окружение чаще усиливают инвестиционный потенциал.")
            self._add_score(PERMANENT_HOME, 10, "Освоенное окружение упрощает круглогодичное проживание.")

        self._set_category("location", "Локация и экология", level, summary)

    def _apply_cross_rules(self):
        category = self.answers.get("q_category")
        area = self.answers.get("q_area")
        road = self.answers.get("q_road")
        water = self.answers.get("q_water")
        electricity = self.answers.get("q_elec")
        eco = self.answers.get("q_eco")
        close_city = self.answers.get("q_distance") == "close"

        if (
            category == "izhs"
            and self.derived.get("infra") == "Высокий"
            and self.derived.get("physical") == "Высокий"
            and self.derived.get("location") == "Высокий"
        ):
            self._add_score(PERMANENT_HOME, 35, "Связка ИЖС + сильная инфраструктура + хорошая физика участка делает сценарий ПМЖ основным.")

        if (
            category == "snt"
            and self.derived.get("infra") in {"Высокий", "Средний"}
            and self.derived.get("location") in {"Высокий", "Средний"}
        ):
            self._add_score(SEASONAL_DACHA, 20, "СНТ с рабочей инфраструктурой и нормальной локацией почти всегда выигрывает как дачный формат.")
            self._add_score(PERMANENT_HOME, 15, "Хорошее СНТ можно рассматривать и как компромиссное ПМЖ.")

        if category == "lph" and area == "large":
            self._add_score(FARM_LPH, 35, "Большой участок ЛПХ максимально логичен под хозяйство, теплицы или небольшую ферму.")

        if area == "small" and close_city and road == "asphalt":
            self._add_score(COMMERCIAL, 25, "Небольшой участок с хорошим подъездом рядом с городом интересен как объект для инвестиций и перепродажи.")

        if eco == "forest" and road == "ground":
            self._add_score(SEASONAL_DACHA, 15, "Лесное окружение и неидеальный подъезд типично ведут к дачному сценарию.")

        if self.derived.get("infra") == "Низкий" and self.derived.get("physical") == "Низкий":
            self._add_score(REJECT, 25, "Слабая инфраструктура одновременно со сложным участком делает покупку рискованной.")

        if water == "swamp" and road == "ground" and electricity == "no":
            self._add_score(REJECT, 35, "Болото, слабый подъезд и отсутствие достаточного электричества вместе формируют почти неликвидный актив.")

    def _build_recommendations(self, force_reject=False):
        ordered_scores = sorted(self.scores.items(), key=lambda item: item[1], reverse=True)

        if force_reject:
            ordered_scores = [(REJECT, self.scores[REJECT])]

        self.recommendations = []
        for label, score in ordered_scores[:3]:
            if score <= 0:
                continue
            reasons_text = "\n".join(f"- {reason}" for reason in self.reasons[label])
            self.recommendations.append(
                {
                    "label": label,
                    "stack": label,
                    "score": score,
                    "reason": f"Общий балл: {score}\nОбоснование:\n{reasons_text}",
                }
            )

        if not self.recommendations:
            fallback_reason = "Система не смогла собрать достаточный профиль преимуществ. Лучше отказаться от покупки или провести дополнительную проверку."
            self.recommendations.append(
                {
                    "label": REJECT,
                    "stack": REJECT,
                    "score": 1,
                    "reason": f"Общий балл: 1\nОбоснование:\n- {fallback_reason}",
                }
            )


FrontendExpert = LandPlotExpert
