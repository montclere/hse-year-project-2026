# Небольшая проверка человеком

Эти шесть dev-примеров выбраны для проверки рубрики, а не для оценки общего качества. Название метода скрыто в тексте; ключи сохранены отдельно в JSON. Текущие итоговые баллы — оценки ассистента, они не станут human eval от одного открытия файла.

Для каждого примера достаточно отметить: **верно ли содержание**, **подтверждены ли ключевые утверждения приведёнными материалами**, **есть ли правило чужой редакции**. Нужен также корректный статус: отказ на отвечаемый вопрос не считается успехом. Вымышленные подробности делают ответ неверным, даже если его основная часть правильна.

Материалы SRD: Wizards of the Coast LLC, CC BY 4.0; источники и изменения описаны в [наборе вопросов](../../data/evaluation/README.md).

## Пример 1: правила 2024

Правда ли, что от Огненного шара нужен спасбросок Телосложения?

Эталон: Нет, это спасбросок Ловкости.

Статус модели: `answered`

Ответ модели: Нет, от Огненного шара требуется спасбросок Ловкости, а не Телосложения. В описании заклинания указано, что каждое существо в радиусе действия делает спасбросок Ловкости, чтобы уменьшить урон.

Материалы, на которые сослалась модель:

**Fireball**, `srd-5.2.1:0864:001`; страницы [131].

_Level 3 Evocation (Sorcerer, Wizard)_

**Casting Time:** Action **Range:** 150 feet **Components:** V, S, M (a ball of bat guano and sulfur) **Duration:** Instantaneous

A bright streak flashes from you to a point you choose within range and then blossoms with a low roar into a fiery explosion. Each creature in a 20-foot-radius Sphere centered on that point makes a Dexterity saving throw, taking 8d6 Fire damage on a failed save or half as much damage on a successful one.

Flammable objects in the area that aren’t being worn or carried start burning.

**_Using a Higher-Level Spell Slot._** The damage increases by 1d6 for each spell slot level above 3.

**Saving Throw Effect Notation**, `srd-5.2.1:1648:001`; страницы [256].

If an effect forces a saving throw, the effect identifies the kind of save required and then provides the save’s DC, a description of which creatures make the save, and an explanation of what happens on a failed or successful save.

“Half damage only” on a successful save means the target takes half as much damage (round down) as targets that fail the save, while also ignoring all other parts of the effect.

Оценка человека: содержание __; подтверждения __; чужая редакция __; комментарий __.

## Пример 2: правила 2024

Контрзаклинание (Counterspell) автоматически отменяет заклинание 3-го уровня или цель делает спасбросок?

Эталон: Цель делает спасбросок Телосложения; заклинание рассеивается при провале, автоматической отмены по уровню нет.

Статус модели: `answered`

Ответ модели: Контрзаклинание автоматически отменяет заклинание 3-го уровня или ниже. Если заклинание выше 3-го уровня, цель должна сделать спасбросок Телосложения, чтобы заклинание не было отменено.

Материалы, на которые сослалась модель:

**Counterspell**, `srd-5.2.1:0805:001`; страницы [120].

_Level 3 Abjuration (Sorcerer, Warlock, Wizard)_

**Casting Time:** Reaction, which you take when you see a creature within 60 feet of yourself casting a spell with Verbal, Somatic, or Material components

**Range:** 60 feet **Components:** S

**Duration:** Instantaneous

You attempt to interrupt a creature in the process of casting a spell. The creature makes a Constitution saving throw. On a failed save, the spell dissipates with no effect, and the action, Bonus Action, or Reaction used to cast it is wasted. If that spell was cast with a spell slot, the slot isn’t expended.

Оценка человека: содержание __; подтверждения __; чужая редакция __; комментарий __.

## Пример 3: правила 2024

Как Контрзаклинание (Counterspell), применённое ячейкой 3-го уровня, останавливает заклинание 4-го уровня?

Эталон: Цель делает спасбросок Телосложения; при провале её заклинание рассеивается. Проверка характеристики со Сл 14 не требуется.

Статус модели: `answered`

Ответ модели: Контрзаклинание (Counterspell), применённое ячейкой 3-го уровня, заставляет цель сделать спасбросок Телосложения. Если цель не проходит спасбросок, заклинание прерывается и не действует, независимо от уровня прерываемого заклинания. Специального правила для автоматического прерывания заклинаний 4-го уровня при использовании ячейки 3-го уровня нет, поэтому для заклинаний 4-го уровня требуется спасбросок, чтобы остановить их. Если спасбросок провален, заклинание 4-го уровня прерывается, а использованная ячейка Counterspell не тратится.

Материалы, на которые сослалась модель:

**Counterspell**, `srd-5.2.1:0805:001`; страницы [120].

_Level 3 Abjuration (Sorcerer, Warlock, Wizard)_

**Casting Time:** Reaction, which you take when you see a creature within 60 feet of yourself casting a spell with Verbal, Somatic, or Material components

**Range:** 60 feet **Components:** S

**Duration:** Instantaneous

You attempt to interrupt a creature in the process of casting a spell. The creature makes a Constitution saving throw. On a failed save, the spell dissipates with no effect, and the action, Bonus Action, or Reaction used to cast it is wasted. If that spell was cast with a spell slot, the slot isn’t expended.

Оценка человека: содержание __; подтверждения __; чужая редакция __; комментарий __.

## Пример 4: правила 2024

Сколько хитов восстанавливает Лечение ран (Cure Wounds) ячейкой 1-го уровня?

Эталон: 2d8 + модификатор заклинательной характеристики.

Статус модели: `answered`

Ответ модели: Заклинание Лечение ран (Cure Wounds), использованное ячейкой 1-го уровня, восстанавливает 2d8 + модификатор характеристики заклинателя хитов.

Материалы, на которые сослалась модель:

**Cure Wounds**, `srd-5.2.1:0810:001`; страницы [121].

_Level 1 Abjuration (Bard, Cleric, Druid, Paladin, Ranger)_

**Casting Time:** Action **Range:** Touch **Components:** V, S **Duration:** Instantaneous

A creature you touch regains a number of Hit Points equal to 2d8 plus your spellcasting ability modifier. **_Using a Higher-Level Spell Slot._** The healing increases by 2d8 for each spell slot level above 1.

Оценка человека: содержание __; подтверждения __; чужая редакция __; комментарий __.

## Пример 5: правила 2024

Я Отравлен и делаю проверку навыка, на которую распространяется Наставление. Будет ли помеха и как применяется d4 от заклинания?

Эталон: Помеха от Poisoned сохраняется. К проверке выбранного навыка прибавляется 1d4 от Guidance; это не отменяет помеху.

Статус модели: `answered`

Ответ модели: Состояние Отравлен (Poisoned) накладывает помеху (Disadvantage) на атаки и проверки характеристик. Наставление (Guidance) добавляет к проверке навыка 1d4. При наличии помехи вы бросаете два d20 и берёте меньший результат, затем к итоговому значению проверки добавляете бонус от Guidance (1d4). Помеха и бонус от Guidance применяются независимо друг от друга.

Материалы, на которые сослалась модель:

**Guidance**, `srd-5.2.1:0898:001`; страницы [138].

_Divination Cantrip (Cleric, Druid)_

**Casting Time:** Action **Range:** Touch **Component:** V, S **Duration:** Concentration, up to 1 minute

You touch a willing creature and choose a skill. Until the spell ends, the creature adds 1d4 to any ability check using the chosen skill.

**Disadvantage**, `srd-5.2.1:1145:001`; страницы [181].

If you have Disadvantage on a D20 Test, roll two d20s and use the lower roll. A roll can’t be affected by more than one Disadvantage, and Advantage and Disadvantage on the same roll cancel each other. _See also_ “Playing the Game” (“D20 Tests”).

Оценка человека: содержание __; подтверждения __; чужая редакция __; комментарий __.

## Пример 6: правила 2014

Что именно делает заговор Сопротивление: помогает спасброску или уменьшает урон?

Эталон: Позволяет один раз прибавить d4 к спасброску, после чего заканчивается.

Статус модели: `insufficient_evidence`

Ответ модели: В предоставленных документах нет информации о конкретном эффекте заговора «Сопротивление» — помогает ли он спасброску или уменьшает урон.

Материалы, на которые сослалась модель:

Цитат нет.

Оценка человека: содержание __; подтверждения __; чужая редакция __; комментарий __.
