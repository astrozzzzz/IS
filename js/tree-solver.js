const LABELS = {
	permanent: 'ПМЖ / Капитальный дом',
	dacha: 'Дача / Сезонный отдых',
	farm: 'Фермерское хозяйство / ЛПХ',
	commercial: 'Коммерция / Инвестиция',
	reject: 'Неликвид / Отказ от покупки',
};

function createScores() {
	return {
		[LABELS.permanent]: 0,
		[LABELS.dacha]: 0,
		[LABELS.farm]: 0,
		[LABELS.commercial]: 0,
		[LABELS.reject]: 0,
	};
}

function createReasons(scores) {
	return Object.fromEntries(Object.keys(scores).map(label => [label, []]));
}

function addScore(state, label, points, reason) {
	state.scores[label] += points;
	state.reasons[label].push(reason);
	state.logs.push(`${label}: ${points > 0 ? '+' : ''}${points} баллов. ${reason}`);
}

function setCategory(state, key, title, level, summary) {
	state.categories[key] = { title, level, summary };
	state.derived[key] = level;
	state.logs.push(`${title}: ${level}. ${summary}`);
}

function evaluatePlot(answers) {
	const state = {
		scores: createScores(),
		reasons: createReasons(createScores()),
		logs: [],
		categories: {},
		derived: {},
	};

	if (answers.q_zouit === 'yes') {
		setCategory(
			state,
			'law',
			'Юридический статус',
			'Критический запрет',
			'Ограничения по ЗОУИТ делают участок высокорисковым активом.',
		);
		addScore(
			state,
			LABELS.reject,
			300,
			'Наличие охранных зон требует отдельной глубокой проверки и сильно снижает ликвидность.',
		);
		return buildResult(state, true);
	}

	assessLegal(state, answers);
	assessInfrastructure(state, answers);
	assessPhysical(state, answers);
	assessLocation(state, answers);
	applyCrossRules(state, answers);

	return buildResult(state, false);
}

function assessLegal(state, answers) {
	if (answers.q_category === 'izhs') {
		setCategory(
			state,
			'law',
			'Юридический статус',
			'Сильный',
			'ИЖС лучше всего подходит под капитальное жилое строительство и перепродажу.',
		);
		addScore(state, LABELS.permanent, 40, 'ИЖС напрямую поддерживает строительство жилого дома для ПМЖ.');
		addScore(state, LABELS.commercial, 10, 'ИЖС в сильной локации остается ликвидным активом.');
		return;
	}

	if (answers.q_category === 'snt') {
		setCategory(
			state,
			'law',
			'Юридический статус',
			'Гибкий',
			'СНТ обычно сильнее всего раскрывается как дачный формат.',
		);
		addScore(state, LABELS.dacha, 40, 'СНТ естественным образом подходит для отдыха и сезонного проживания.');
		addScore(state, LABELS.permanent, 15, 'При хорошей инфраструктуре СНТ можно рассматривать и под ПМЖ.');
		return;
	}

	setCategory(
		state,
		'law',
		'Юридический статус',
		'Профильный',
		'ЛПХ лучше всего работает в хозяйственном сценарии, особенно на большой площади.',
	);
	addScore(state, LABELS.farm, 45, 'ЛПХ логичнее всего использовать под хозяйство или фермерскую модель.');
	addScore(state, LABELS.permanent, 10, 'Дом на ЛПХ возможен, но это не основной сценарий.');
}

function assessInfrastructure(state, answers) {
	const gas = answers.q_gas === 'yes';
	const electricity = answers.q_elec === 'yes';
	const road = answers.q_road === 'asphalt';
	const internet = answers.q_internet === '4g';
	const infraPoints = Number(gas) + Number(electricity) + Number(road) + Number(internet);

	if (infraPoints >= 4) {
		setCategory(
			state,
			'infra',
			'Уровень инфраструктуры',
			'Высокий',
			'Коммуникации и доступность подходят для круглогодичного использования.',
		);
		addScore(state, LABELS.permanent, 30, 'Сильная инфраструктура поддерживает комфортное ПМЖ.');
		addScore(state, LABELS.commercial, 25, 'Развитые коммуникации повышают инвестиционную привлекательность.');
		addScore(state, LABELS.dacha, 10, 'Для дачи такая инфраструктура тоже полезна.');
	} else if (infraPoints >= 2) {
		setCategory(
			state,
			'infra',
			'Уровень инфраструктуры',
			'Средний',
			'Базовая инфраструктура есть, но часть вещей придется улучшать.',
		);
		addScore(state, LABELS.dacha, 20, 'Среднего уровня инфраструктуры обычно хватает для дачи.');
		addScore(state, LABELS.permanent, 15, 'ПМЖ возможно, но с дополнительными вложениями.');
		addScore(state, LABELS.farm, 10, 'Для хозяйства средняя инфраструктура допустима.');
		addScore(state, LABELS.commercial, 10, 'Инвестиционный сценарий возможен, но без премии за качество.');
	} else {
		setCategory(
			state,
			'infra',
			'Уровень инфраструктуры',
			'Низкий',
			'Коммуникаций мало, комфортное использование ограничено.',
		);
		addScore(state, LABELS.dacha, 15, 'Слабая инфраструктура чаще приемлема только в дачном формате.');
		addScore(state, LABELS.farm, 15, 'Для хозяйства низкая инфраструктура менее критична.');
		addScore(state, LABELS.reject, 20, 'Недостаток коммуникаций снижает ликвидность и повышает бюджет входа.');
	}

	if (!electricity) {
		addScore(
			state,
			LABELS.reject,
			15,
			'Отсутствие электричества 15 кВт и выше ограничивает почти все сценарии использования.',
		);
	}
	if (gas) {
		addScore(state, LABELS.permanent, 10, 'Газ усиливает сценарий ПМЖ.');
	}
	if (road) {
		addScore(state, LABELS.permanent, 10, 'Асфальтированный подъезд полезен для круглогодичного проживания.');
		addScore(state, LABELS.commercial, 10, 'Хороший подъезд усиливает ликвидность и инвестиционную ценность.');
	} else {
		addScore(state, LABELS.dacha, 10, 'Грунтовый подъезд еще допустим для дачи.');
	}
	if (internet) {
		addScore(state, LABELS.permanent, 5, 'Нормальная связь поддерживает повседневное использование участка.');
	} else {
		addScore(state, LABELS.reject, 5, 'Плохая связь дополнительно ограничивает комфорт.');
	}
}

function assessPhysical(state, answers) {
	const foundationEasy = answers.q_relief === 'flat' && answers.q_water === 'dry';
	const physicalPoints =
		Number(foundationEasy) + Number(answers.q_area !== 'small') + Number(answers.q_shape === 'square');

	if (physicalPoints >= 3) {
		setCategory(
			state,
			'physical',
			'Физический потенциал',
			'Высокий',
			'Участок удобен для строительства и дальнейшего использования.',
		);
	} else if (physicalPoints >= 2) {
		setCategory(
			state,
			'physical',
			'Физический потенциал',
			'Средний',
			'Строительство возможно, но параметры участка неидеальны.',
		);
	} else {
		setCategory(
			state,
			'physical',
			'Физический потенциал',
			'Низкий',
			'Участок сложен для стройки или имеет слабую конфигурацию.',
		);
	}

	if (foundationEasy) {
		addScore(state, LABELS.permanent, 25, 'Ровный сухой участок снижает стоимость и риски стройки.');
		addScore(state, LABELS.commercial, 10, 'Простой фундамент делает участок привлекательнее как актив.');
	} else {
		addScore(state, LABELS.dacha, 10, 'Сложный фундамент чаще терпят при дачном сценарии.');
		addScore(state, LABELS.reject, 15, 'Сложный рельеф или вода повышают риск затрат.');
	}

	if (answers.q_area === 'small') {
		addScore(state, LABELS.dacha, 10, 'Маленький участок логичен для компактной дачи.');
		addScore(
			state,
			LABELS.commercial,
			15,
			'Небольшой участок можно рассматривать как инвестиционный продукт в сильной локации.',
		);
	} else if (answers.q_area === 'medium') {
		addScore(state, LABELS.permanent, 20, 'Площадь 6-15 соток оптимальна для жилого дома.');
		addScore(state, LABELS.dacha, 10, 'Средний размер универсален для отдыха и жизни.');
	} else {
		addScore(state, LABELS.farm, 30, 'Большая площадь лучше всего раскрывает хозяйственный сценарий.');
		addScore(state, LABELS.permanent, 10, 'На большом участке можно разместить дом и хозблок.');
		addScore(state, LABELS.commercial, 10, 'Крупный участок интересен для развития или деления.');
	}

	if (answers.q_shape === 'square') {
		addScore(state, LABELS.permanent, 10, 'Правильная форма помогает рационально разместить дом и постройки.');
		addScore(state, LABELS.dacha, 5, 'Квадратную форму проще благоустраивать.');
	} else {
		addScore(state, LABELS.dacha, 10, 'Узкую форму проще принять в дачном формате, чем в капитальном.');
		addScore(state, LABELS.reject, 10, 'Узкая форма ограничивает варианты застройки.');
	}

	if (answers.q_water === 'swamp') {
		addScore(state, LABELS.reject, 20, 'Высокие грунтовые воды критичны для капитального строительства.');
	}
}

function assessLocation(state, answers) {
	const social = answers.q_social === 'near';
	const transport = answers.q_transport === 'station';
	const closeCity = answers.q_distance === 'close';
	const ecoForest = answers.q_eco === 'forest';
	const locationPoints = Number(social) + Number(transport) + Number(closeCity);

	if (locationPoints >= 3) {
		setCategory(
			state,
			'location',
			'Локация и экология',
			'Высокий',
			'Локация удобна для жизни и сильна для инвестиций.',
		);
	} else if (locationPoints >= 1) {
		setCategory(state, 'location', 'Локация и экология', 'Средний', 'Локация рабочая, но не без компромиссов.');
	} else {
		setCategory(
			state,
			'location',
			'Локация и экология',
			'Низкий',
			'Локация удаленная и подходит только под часть сценариев.',
		);
	}

	if (closeCity) {
		addScore(state, LABELS.permanent, 20, 'Близость к городу усиливает сценарий ПМЖ.');
		addScore(state, LABELS.commercial, 25, 'Близость к городу обычно повышает стоимость участка.');
	} else {
		addScore(state, LABELS.dacha, 15, 'Удаленные участки чаще покупают под сезонный формат.');
		addScore(state, LABELS.farm, 15, 'Для хозяйства удаленность от города не так критична.');
	}

	if (social) {
		addScore(state, LABELS.permanent, 15, 'Социальная инфраструктура рядом важна для повседневной жизни.');
		addScore(state, LABELS.commercial, 10, 'Сервисы поблизости упрощают перепродажу.');
	} else {
		addScore(state, LABELS.dacha, 10, 'Для дачи дефицит сервисов менее критичен.');
		addScore(state, LABELS.farm, 10, 'Хозяйственное использование не так чувствительно к социальной инфраструктуре.');
	}

	if (transport) {
		addScore(state, LABELS.permanent, 10, 'Общественный транспорт повышает доступность участка.');
		addScore(state, LABELS.commercial, 10, 'Транспортная доступность усиливает ликвидность.');
	} else {
		addScore(state, LABELS.dacha, 5, 'Отсутствие транспорта приемлемее для сезонного отдыха.');
	}

	if (ecoForest) {
		addScore(state, LABELS.dacha, 20, 'Лес и спокойное окружение повышают ценность участка как места отдыха.');
		addScore(state, LABELS.permanent, 10, 'Хорошая экология также усиливает жилой сценарий.');
	} else {
		addScore(state, LABELS.commercial, 20, 'Освоенное окружение лучше работает как инвестиционный сигнал.');
		addScore(state, LABELS.permanent, 10, 'Сформированная застройка поддерживает круглогодичное проживание.');
	}
}

function applyCrossRules(state, answers) {
	if (
		answers.q_category === 'izhs' &&
		state.derived.infra === 'Высокий' &&
		state.derived.physical === 'Высокий' &&
		state.derived.location === 'Высокий'
	) {
		addScore(
			state,
			LABELS.permanent,
			35,
			'ИЖС с сильной инфраструктурой, хорошей физикой участка и сильной локацией почти всегда лучше всего подходит под ПМЖ.',
		);
	}

	if (
		answers.q_category === 'snt' &&
		['Высокий', 'Средний'].includes(state.derived.infra) &&
		['Высокий', 'Средний'].includes(state.derived.location)
	) {
		addScore(
			state,
			LABELS.dacha,
			20,
			'СНТ с рабочей инфраструктурой и нормальной локацией выигрывает как дачный формат.',
		);
		addScore(state, LABELS.permanent, 15, 'Хорошее СНТ можно использовать и как компромиссное ПМЖ.');
	}

	if (answers.q_category === 'lph' && answers.q_area === 'large') {
		addScore(state, LABELS.farm, 35, 'Большой участок ЛПХ особенно силен для хозяйственного использования.');
	}

	if (answers.q_area === 'small' && answers.q_distance === 'close' && answers.q_road === 'asphalt') {
		addScore(
			state,
			LABELS.commercial,
			25,
			'Небольшой участок рядом с городом и хорошим подъездом интересен как инвестиционный актив.',
		);
	}

	if (answers.q_eco === 'forest' && answers.q_road === 'ground') {
		addScore(state, LABELS.dacha, 15, 'Лесное окружение и неидеальный подъезд типично ведут к сценарию дачи.');
	}

	if (state.derived.infra === 'Низкий' && state.derived.physical === 'Низкий') {
		addScore(state, LABELS.reject, 25, 'Слабая инфраструктура вместе со сложным участком делают покупку рискованной.');
	}

	if (answers.q_water === 'swamp' && answers.q_road === 'ground' && answers.q_elec === 'no') {
		addScore(
			state,
			LABELS.reject,
			35,
			'Болото, плохой подъезд и отсутствие нормального электричества формируют почти неликвидный актив.',
		);
	}
}

function buildResult(state, forceReject) {
	let ranked = Object.entries(state.scores)
		.sort((left, right) => right[1] - left[1])
		.filter(([, score]) => score > 0);

	if (forceReject) {
		ranked = [[LABELS.reject, state.scores[LABELS.reject]]];
	}

	const recommendations = ranked.slice(0, 3).map(([label, score]) => ({
		label,
		score,
		reason: state.reasons[label],
	}));

	return {
		categories: Object.values(state.categories),
		recommendations,
		logs: state.logs,
	};
}

const form = document.getElementById('expert-form');
const resultElement = document.getElementById('result');

function readAnswers() {
	return {
		q_category: document.getElementById('q_category').value,
		q_zouit: document.getElementById('q_zouit').value,
		q_gas: document.getElementById('q_gas').value,
		q_elec: document.getElementById('q_elec').value,
		q_road: document.getElementById('q_road').value,
		q_internet: document.getElementById('q_internet').value,
		q_relief: document.getElementById('q_relief').value,
		q_water: document.getElementById('q_water').value,
		q_area: document.getElementById('q_area').value,
		q_shape: document.getElementById('q_shape').value,
		q_distance: document.getElementById('q_distance').value,
		q_eco: document.getElementById('q_eco').value,
		q_social: document.getElementById('q_social').value,
		q_transport: document.getElementById('q_transport').value,
	};
}

function renderResult(result) {
	if (!result.recommendations.length) {
		resultElement.innerHTML =
			'<div class="result-card"><h3>Результат</h3><p>Не удалось сформировать рекомендацию.</p></div>';
		return;
	}

	const top = result.recommendations[0];
	const categoriesHtml = result.categories
		.map(
			category => `
        <article class="category-card">
          <p class="category-title">${category.title}</p>
          <h4>${category.level}</h4>
          <p>${category.summary}</p>
        </article>
      `,
		)
		.join('');

	const recommendationHtml = result.recommendations
		.map(
			(item, index) => `
        <article class="recommendation-card ${index === 0 ? 'primary' : ''}">
          <p class="recommendation-rank">Вариант ${index + 1}</p>
          <h3>${item.label}</h3>
          <p class="score">${item.score} баллов</p>
          <ul>
            ${item.reason.map(reason => `<li>${reason}</li>`).join('')}
          </ul>
        </article>
      `,
		)
		.join('');

	resultElement.innerHTML = `
    <div class="result-card primary-result">
      <p class="eyebrow">Основной вывод</p>
      <h2>${top.label}</h2>
      <p>Это первая рабочая формализация твоей диаграммы: веса и пороги можно дальше подстроить под твою методику.</p>
    </div>
    <div class="category-grid">${categoriesHtml}</div>
    <div class="recommendation-grid">${recommendationHtml}</div>
  `;
}

form.addEventListener('submit', event => {
	event.preventDefault();
	const result = evaluatePlot(readAnswers());
	renderResult(result);
});

renderResult(evaluatePlot(readAnswers()));
