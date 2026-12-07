/* sale_de language switcher. German is the default language; Russian remains available. */
(() => {
  "use strict";
  const RU_TO_DE = {
  "МАГАЗИНЫ И СКИДКИ": "SHOPS & ANGEBOTE",
  "Выберите категорию": "Kategorie auswählen",
  "↻ Обновить страницу": "↻ Seite aktualisieren",
  "Перезагружает каталог. Цены и ассортимент в таблицах обновляются только после проверки и внесения новых данных.": "Diese Seite lädt den Katalog neu. Preise und Sortiment werden erst nach einer Prüfung und Aktualisierung der Daten geändert.",
  "Сначала выберите интересующую категорию, а затем перейдите к магазинам с подходящими скидками.": "Wählen Sie zuerst eine Kategorie und anschließend einen Shop mit passenden Angeboten.",
  "7 МАГАЗИНОВ": "7 SHOPS",
  "5 МАГАЗИНОВ": "5 SHOPS",
  "1 МАГАЗИН": "1 SHOP",
  "Одежда, обувь и спорт": "Mode, Schuhe & Sport",
  "Одежда, кроссовки, спортивная экипировка, аксессуары и модные аутлеты.": "Kleidung, Sneaker, Sportausrüstung, Accessoires und Fashion-Outlets.",
  "Смотреть магазины": "Shops ansehen",
  "Электроника и техника": "Elektronik & Technik",
  "Ноутбуки, компьютеры, смартфоны, телевизоры, бытовая техника и комплектующие.": "Notebooks, Computer, Smartphones, Fernseher, Haushaltsgeräte und Zubehör.",
  "Дом, товары и супермаркет": "Wohnen, Alltag & Supermarkt",
  "Товары для дома, сада, спорта и повседневных покупок.": "Produkte für Haushalt, Garten, Sport und den täglichen Bedarf.",
  "Проверка магазинов": "Shop-Erreichbarkeit",
  "Проверяем сайты из GitHub Actions. Некоторые магазины блокируют автоматические запросы — это не значит, что сайт недоступен покупателям.": "Wir prüfen die Websites automatisiert über GitHub Actions. Einige Shops blockieren automatisierte Zugriffe; das bedeutet nicht, dass die Website für Kunden nicht erreichbar ist.",
  "Загружаем последний отчёт…": "Der letzte Prüfbericht wird geladen …",
  "Открыть панель администратора ↗": "Admin-Bereich öffnen ↗",
  "Результаты проверки показывают доступность страниц, но не подтверждают актуальность цен и наличие товаров.": "Der Prüfbericht zeigt nur die technische Erreichbarkeit. Er bestätigt weder aktuelle Preise noch die Warenverfügbarkeit.",
  "Выберите категорию, чтобы увидеть магазины. В каждом магазине доступны отдельные подборки скидок и ссылки на официальные предложения.": "Wählen Sie eine Kategorie, um die Shops zu entdecken. Für jeden Shop finden Sie ausgewählte Angebote und Links zu den offiziellen Händlerseiten.",
  "КАТЕГОРИИ МАГАЗИНОВ": "SHOP-KATEGORIEN",
  "Одежда, обувь, спортивные товары и аксессуары.": "Kleidung, Schuhe, Sportartikel und Accessoires.",
  "← Все категории": "← Alle Kategorien",
  "Магазины одежды, обуви, спортивной экипировки и модные аутлеты. Выберите магазин, чтобы открыть его подборку скидок.": "Hier finden Sie Shops für Kleidung, Schuhe, Sportausrüstung und Outlet-Angebote. Wählen Sie einen Shop, um die ausgewählten Angebote zu öffnen.",
  "Подборка товаров со скидками выше 50%, разбитая по категориям.": "Ausgewählte Produkte mit mehr als 50 % Rabatt, nach Kategorien sortiert.",
  "Открыть каталог SportSpar": "SportSpar-Angebote ansehen",
  "Перейти на официальный сайт ↗": "Zum offiziellen Shop ↗",
  "Одежда, обувь, аксессуары и специальные предложения.": "Kleidung, Schuhe, Accessoires und Sonderangebote.",
  "Выбрать разделы CORSO": "CORSO-Bereiche ansehen",
  "H&M Германия": "H&M Deutschland",
  "Женская, мужская и детская одежда, обувь, аксессуары и товары для дома.": "Damen-, Herren- und Kindermode, Schuhe, Accessoires und Wohnartikel.",
  "Выбрать разделы H&M": "H&M-Bereiche ansehen",
  "Outlet46 Германия": "Outlet46 Deutschland",
  "Одежда, обувь, спорт, товары для дома, электроника и повседневные товары со скидками.": "Reduzierte Kleidung, Schuhe, Sportartikel, Haushaltswaren, Elektronik und Alltagsprodukte.",
  "Открыть каталог Outlet46": "Outlet46-Angebote ansehen",
  "adidas Германия": "adidas Deutschland",
  "Спортивная обувь, одежда, аксессуары, коллекции и официальный Outlet.": "Sportschuhe, Bekleidung, Accessoires, Kollektionen und der offizielle Outlet-Bereich.",
  "Выбрать разделы adidas": "adidas-Bereiche ansehen",
  "Zara Германия": "Zara Deutschland",
  "Одежда, обувь и аксессуары Zara для женщин, мужчин и детей.": "Zara-Mode, Schuhe und Accessoires für Damen, Herren und Kinder.",
  "Открыть страницу Zara": "Zara-Seite öffnen",
  "Zalando Lounge Германия": "Zalando Lounge Deutschland",
  "Кампании моды, обуви, аксессуаров и товаров для дома с максимальными скидками свыше 50%.": "Ausgewählte Kampagnen für Mode, Schuhe, Accessoires und Wohnartikel mit beworbenen Maximalrabatten über 50 %.",
  "Открыть предложения Lounge": "Lounge-Angebote ansehen",
  "Вернуться ко всем категориям": "Zurück zu allen Kategorien",
  "Ноутбуки, смартфоны, телевизоры и бытовая техника.": "Notebooks, Smartphones, Fernseher und Haushaltsgeräte.",
  "Магазины электроники, компьютеров, комплектующих и техники для дома. Выберите магазин, чтобы открыть его подборку скидок.": "Hier finden Sie Händler für Elektronik, Computer, Komponenten und Haushaltstechnik. Wählen Sie einen Shop, um die Angebotsübersicht zu öffnen.",
  "MediaMarkt Германия": "MediaMarkt Deutschland",
  "Смартфоны, компьютеры, телевизоры, бытовая техника и акции недели.": "Smartphones, Computer, Fernseher, Haushaltsgeräte und wöchentliche Angebote.",
  "Открыть предложения MediaMarkt": "MediaMarkt-Angebote ansehen",
  "Все акции на сайте ↗": "Alle Aktionen im Shop ↗",
  "Saturn Германия": "Saturn Deutschland",
  "Электроника, смартфоны, компьютеры, ТВ и еженедельные предложения.": "Elektronik, Smartphones, Computer, TV-Geräte und wöchentliche Angebote.",
  "Открыть предложения Saturn": "Saturn-Angebote ansehen",
  "Ноутбуки, ПК, мониторы, комплектующие, смартфоны и предложения недели.": "Notebooks, PCs, Monitore, Komponenten, Smartphones und Wochenangebote.",
  "Открыть предложения NBB": "NBB-Angebote ansehen",
  "Cyberport Германия": "Cyberport Deutschland",
  "Компьютеры, Apple, смартфоны, ТВ, техника для дома и специальные акции.": "Computer, Apple-Produkte, Smartphones, TV-Geräte, Haushaltstechnik und Sonderaktionen.",
  "Открыть предложения Cyberport": "Cyberport-Angebote ansehen",
  "Все предложения на сайте ↗": "Alle Angebote im Shop ↗",
  "ALTERNATE Германия": "ALTERNATE Deutschland",
  "Комплектующие, ПК, ноутбуки, игровые товары, периферия и TagesDeals.": "Komponenten, PCs, Notebooks, Gaming-Produkte, Peripherie und TagesDeals.",
  "Открыть предложения ALTERNATE": "ALTERNATE-Angebote ansehen",
  "Товары для дома, сада и повседневных покупок.": "Produkte für Haushalt, Garten und den täglichen Bedarf.",
  "← На главную": "← Zur Startseite",
  "Супермаркеты и магазины с товарами для дома, сада, спорта и повседневной жизни. Выберите магазин, чтобы открыть его подборку скидок.": "Supermärkte und Shops für Haushalt, Garten, Sport und den täglichen Bedarf. Wählen Sie einen Shop, um die ausgewählten Angebote zu öffnen.",
  "Lidl Германия": "Lidl Deutschland",
  "Техника, товары для дома, одежда, спорт, сад и другие товары со скидками более 50%.": "Technik, Haushaltswaren, Kleidung, Sport- und Gartenartikel sowie weitere Produkte mit mehr als 50 % Rabatt.",
  "Открыть каталог Lidl": "Lidl-Angebote ansehen",
  "КАТАЛОГ СКИДОК": "ANGEBOTSKATALOG",
  "← Все магазины": "← Alle Shops",
  "SportSpar — скидки выше 50%": "SportSpar – Angebote mit mehr als 50 % Rabatt",
  "Товары сгруппированы по категориям. Нажмите на название товара, чтобы открыть его на SportSpar.": "Die Produkte sind nach Kategorien gruppiert. Klicken Sie auf einen Produktnamen, um ihn bei SportSpar aufzurufen.",
  "Важно:": "Hinweis:",
  "здесь собраны 78 позиций из предыдущей подборки, а не весь актуальный каталог магазина. Категории определены по названию товара. Для большинства товаров ссылка ведёт на поиск по сайту SportSpar; цены, скидки и наличие могут измениться.": "Diese Übersicht enthält 78 Artikel aus einer früheren Zusammenstellung und nicht das vollständige aktuelle Sortiment. Die Kategorien wurden anhand der Produktnamen zugeordnet. Die meisten Links führen zur Suche auf der SportSpar-Website. Preise, Rabatte und Verfügbarkeit können sich ändern.",
  "Женская обувь": "Damenschuhe",
  "Обувь (унисекс / пол не указан)": "Schuhe (unisex / Geschlecht nicht angegeben)",
  "Женская одежда": "Damenbekleidung",
  "Мужская одежда": "Herrenbekleidung",
  "Детская одежда и товары": "Kinderkleidung und Artikel",
  "Одежда (пол не указан)": "Bekleidung (Geschlecht nicht angegeben)",
  "Аксессуары и спорттовары": "Accessoires und Sportartikel",
  "5 товаров": "5 Artikel",
  "9 товаров": "9 Artikel",
  "10 товаров": "10 Artikel",
  "4 товаров": "4 Artikel",
  "30 товаров": "30 Artikel",
  "7 товаров": "7 Artikel",
  "Источник исходной подборки: раздел": "Quelle der ursprünglichen Zusammenstellung: Bereich",
  "акций SportSpar": "SportSpar-Angebote",
  "Перед покупкой проверьте актуальную цену, скидку и наличие размеров.": "Bitte prüfen Sie vor dem Kauf den aktuellen Preis, den Rabatt und die verfügbaren Größen.",
  "ВТОРОЙ МАГАЗИН": "CORSO-SHOP",
  "Выберите интересующий раздел и перейдите в официальный каталог.": "Wählen Sie den gewünschten Bereich und wechseln Sie zum offiziellen Katalog.",
  "CORSO работает как B2B-магазин для зарегистрированных предпринимателей. Для оформления заказа требуется подтверждение коммерческого статуса; цены в каталоге могут быть доступны после входа.": "CORSO ist ein B2B-Shop für registrierte Geschäftskunden. Für Bestellungen ist ein Nachweis des gewerblichen Status erforderlich. Preise können erst nach der Anmeldung sichtbar sein.",
  "CORSO — акционные товары со скидкой от 70%": "CORSO – Aktionsartikel mit 70 % Rabatt und mehr",
  "На официальной странице акций CORSO сейчас доступны следующие диапазоны скидок:": "Auf der offiziellen CORSO-Aktionsseite werden derzeit folgende Rabattstufen angezeigt:",
  "Размер скидки": "Rabattstufe",
  "Количество товаров": "Anzahl der Artikel",
  "Каталог": "Katalog",
  "Открыть ↗": "Öffnen ↗",
  "90% и выше": "90 % und mehr",
  "Всего: 1 807 товаров со скидкой от 70%.": "Insgesamt: 1.807 Artikel mit mindestens 70 % Rabatt.",
  "Почему здесь пока нет списка отдельных артикулов и цен:": "Warum hier noch keine einzelnen Artikel und Preise aufgeführt sind:",
  "публичная версия CORSO показывает названия акционных товаров, но цены скрыты до входа в аккаунт, а фильтр скидки отображается только как диапазон с количеством. Поэтому нельзя достоверно определить, какие именно артикулы относятся к каждой группе, и подтвердить все товары со скидкой 50–69%. Я не стал выдавать непроверенные позиции за товары со скидкой выше 50%.": "Die öffentliche CORSO-Seite zeigt Namen von Aktionsartikeln, blendet Preise jedoch bis zur Anmeldung aus. Der Rabattfilter zeigt nur Stufen und Artikelzahlen. Deshalb lässt sich nicht zuverlässig feststellen, welche Artikel zu welcher Stufe gehören oder welche Artikel 50–69 % Rabatt haben. Nicht bestätigte Artikel werden hier nicht als Angebote mit mehr als 50 % Rabatt ausgegeben.",
  "Открыть полный каталог акций CORSO ↗": "Alle CORSO-Aktionen öffnen ↗",
  "Новинки": "Neuheiten",
  "Новые поступления и товары": "Neue Artikel und Produkte",
  "Женская одежда и обувь": "Damenmode und Schuhe",
  "Раздел для женщин": "Bereich für Damen",
  "Мужская одежда и обувь": "Herrenmode und Schuhe",
  "Раздел для мужчин": "Bereich für Herren",
  "Детская обувь": "Kinderschuhe",
  "Обувь для детей": "Schuhe für Kinder",
  "Акции и специальные предложения": "Aktionen und Sonderangebote",
  "Текущие предложения CORSO": "Aktuelle CORSO-Angebote",
  "Бренды": "Marken",
  "Каталог брендов": "Markenübersicht",
  "Условия заказа и помощь": "Bestellinformationen und Hilfe",
  "Регистрация и требования к покупателям": "Registrierung und Voraussetzungen für Käufer",
  "Официальный сайт:": "Offizielle Website:",
  "ТРЕТИЙ МАГАЗИН": "H&M-SHOP",
  "Быстрые ссылки на официальный немецкий сайт H&M и основные разделы ассортимента.": "Direktlinks zur offiziellen deutschen H&M-Website und zu den wichtigsten Sortimentsbereichen.",
  "цены, наличие, размеры, условия доставки и акции могут меняться. Ссылки ведут на официальный сайт H&M Germany; некоторые страницы и предложения могут зависеть от региона и настроек сайта.": "Preise, Verfügbarkeit, Größen, Lieferbedingungen und Aktionen können sich ändern. Die Links führen zur offiziellen H&M-Website in Deutschland. Einige Seiten und Angebote können je nach Region und Website-Einstellungen variieren.",
  "Женщинам": "Damen",
  "Одежда, обувь и аксессуары": "Kleidung, Schuhe und Accessoires",
  "Мужчинам": "Herren",
  "Одежда и аксессуары": "Kleidung und Accessoires",
  "Детям": "Kinder",
  "Дом": "Wohnen",
  "Текстиль и товары для интерьера": "Heimtextilien und Wohnaccessoires",
  "Распродажа": "Sale",
  "Товары со скидками на H&M Germany": "Reduzierte Artikel bei H&M Deutschland",
  "Главная страница H&M": "H&M-Startseite",
  "Официальный немецкий сайт": "Offizielle deutsche Website",
  "H&M Germany — товары со скидкой больше 50%": "H&M Deutschland – Artikel mit mehr als 50 % Rabatt",
  "Ниже — отдельные карточки товаров H&M Germany. Названия кликабельны и открывают непосредственно страницу товара, а не общий список распродажи. Включены только позиции со скидкой строго выше 50%. Проверено 7 декабря 2026 года; цена и наличие размеров могут меняться.": "Unten finden Sie einzelne Produktkarten von H&M Deutschland. Die Produktnamen führen direkt zur jeweiligen Produktseite und nicht nur zur allgemeinen Sale-Übersicht. Aufgeführt werden ausschließlich Artikel mit einem Rabatt von mehr als 50 %. Geprüft am 7. Dezember 2026; Preise und Größenverfügbarkeit können sich ändern.",
  "Товар — прямая ссылка H&M": "Produkt – direkter Link zu H&M",
  "Цена сейчас": "Aktueller Preis",
  "Обычная цена": "Ursprünglicher Preis",
  "Скидка": "Rabatt",
  "Брюки из льняной смеси с отворотом": "Leinenmix-Hose mit Umschlag",
  "Купальник с формованными чашками": "Badeanzug mit geformten Cups",
  "Комплект MAMA: футболка и юбка": "MAMA-Set: T-Shirt und Rock",
  "Муслиновые брюки с завязками": "Musselin-Hose mit Bindeband",
  "Топ из джерси с квадратным вырезом": "Jersey-Top mit eckigem Ausschnitt",
  "Асимметричный топ с завязкой на шее": "Asymmetrisches Neckholder-Top",
  "Блузка с защипами": "Bluse mit Falten-Details",
  "это товары с прямыми карточками, найденные в доступной выдаче H&M. Ассортимент распродажи содержит тысячи позиций и загружается постранично, поэтому список не следует считать полным экспортом всего сайта. H&M может изменить цену, остатки и доступные размеры; проверяйте их на карточке перед заказом. Товары со скидкой ровно 50% в этот список не включены.": "Dies sind direkt verlinkte Artikel aus den verfügbaren H&M-Ergebnissen. Der Sale umfasst Tausende Produkte und wird seitenweise geladen; diese Auswahl ist daher kein vollständiger Export des gesamten Shops. H&M kann Preise, Bestände und verfügbare Größen ändern. Bitte prüfen Sie die Angaben vor der Bestellung auf der Produktseite. Artikel mit genau 50 % Rabatt sind nicht enthalten.",
  "Женская распродажа ↗": "Damen-Sale ↗",
  "Мужская распродажа ↗": "Herren-Sale ↗",
  "Домашние товары ↗": "Home-Produkte ↗",
  "hm.com — Германия ↗": "hm.com – Deutschland ↗",
  "Outlet46 Germany — товары со скидками": "Outlet46 Deutschland – reduzierte Artikel",
  "Подборка товаров с официальной главной страницы Outlet46, цены и размеры скидок указаны так, как показаны на сайте при проверке. Фото убраны; ссылки ведут на карточки товаров.": "Auswahl von Produkten der offiziellen Outlet46-Startseite. Preise und Rabatte entsprechen den Angaben zum Zeitpunkt der Prüfung. Produktbilder werden hier nicht angezeigt; die Links führen zu den jeweiligen Produktseiten.",
  "Раздел": "Kategorie",
  "Товар": "Produkt",
  "Было": "Vorher",
  "Ссылка": "Link",
  "Свет и декор": "Licht und Dekoration",
  "Дом и хранение": "Wohnen und Aufbewahrung",
  "Игрушки": "Spielzeug",
  "Электроника": "Elektronik",
  "неполная комплектация": "unvollständiger Lieferumfang",
  "Кухня": "Küche",
  "Дом и сад": "Haus und Garten",
  "Туризм и отдых": "Camping und Freizeit",
  "TREKSTONE складной кемпинговый стул с держателем для напитков, B-Ware": "TREKSTONE Klapp-Campingstuhl mit Getränkehalter, B-Ware",
  "10 LED-колибри — солнечная гирлянда, 180 см, B-Ware": "10 LED-Kolibris – Solar-Lichterkette, 180 cm, B-Ware",
  "Канцелярия": "Schreibwaren",
  "Спорт / одежда": "Sport / Bekleidung",
  "В таблице собраны проверенные позиции с первых доступных страниц каталога; добавляются партиями. Это ещё не полный ассортимент: сайт показывает тысячи товаров и подгружает их страницами; карточки и цены добавляются только после проверки. У товаров B-Ware возможны следы возврата или повреждение упаковки — детали указаны в карточке.": "Die Tabelle enthält geprüfte Artikel von den ersten verfügbaren Katalogseiten; weitere Positionen werden schrittweise ergänzt. Dies ist noch nicht das vollständige Sortiment: Der Shop zeigt Tausende Produkte und lädt sie seitenweise nach. Produktkarten und Preise werden erst nach einer Prüfung aufgenommen. B-Ware kann Rückgabe- oder Verpackungsspuren aufweisen; Einzelheiten stehen auf der Produktseite.",
  "Открыть весь каталог Outlet46 ↗": "Gesamten Outlet46-Katalog öffnen ↗",
  "adidas Germany — скидки 50% и выше": "adidas Deutschland – Angebote mit 50 % Rabatt und mehr",
  "Только позиции с подтверждённой скидкой не менее 50%. Фото удалены.": "Nur Artikel mit bestätigtem Rabatt von mindestens 50 %. Produktbilder werden nicht angezeigt.",
  "Статус полноты:": "Umfang der Auswahl:",
  "сейчас в официальном фильтре adidas «Letzte Größen · Outlet» отображается 769 товаров со скидкой от 50% на 17 страницах. В таблицу внесены 9 товаров, для которых удалось напрямую проверить карточку, цену и ссылку; это ещё не все 769. Остальные страницы требуют последовательной проверки карточек, иначе нельзя достоверно заполнить цены и ссылки.": "Im offiziellen adidas-Filter „Letzte Größen · Outlet“ werden derzeit 769 Artikel mit mindestens 50 % Rabatt auf 17 Seiten angezeigt. In dieser Tabelle stehen 9 Artikel, deren Produktseite, Preis und Link direkt geprüft werden konnten – nicht alle 769 Artikel. Weitere Seiten müssen einzeln geprüft werden, bevor Preise und Links zuverlässig übernommen werden können.",
  "Открыть официальный фильтр adidas: скидка от 50%": "Offiziellen adidas-Filter öffnen: mindestens 50 % Rabatt",
  "Товары со скидкой выше 50%": "Artikel mit mehr als 50 % Rabatt",
  "Подборка подтверждённых товаров с немецкого сайта Zara. В список включены предложения, где опубликованная скидка строго больше 50%.": "Auswahl bestätigter Angebote von der deutschen Zara-Website. Enthalten sind nur Artikel, deren ausgewiesener Rabatt über 50 % liegt.",
  "Найдено 2 позиции со скидкой 53%": "2 Artikel mit 53 % Rabatt gefunden",
  "Проверено 7 декабря 2026 года по карточке товара и официальному разделу мужских костюмов Zara Germany.": "Geprüft am 7. Dezember 2026 anhand der Produktseite und des offiziellen Bereichs für Herrenanzüge von Zara Deutschland.",
  "Мужской клетчатый пиджак Regular Fit, цвет тёмно-синий": "Karierter Herrenblazer in Regular Fit, Dunkelblau",
  "Официальная цена Zara Germany · экономия 53,96 €": "Offizieller Preis von Zara Deutschland · Ersparnis 53,96 €",
  "Открыть товар в Zara ↗": "Artikel bei Zara ansehen ↗",
  "Брюки из мужского костюма Regular Fit в клетку": "Karierte Hose aus einem Herrenanzug in Regular Fit",
  "Официальная цена Zara Germany · экономия 26,96 €": "Offizieller Preis von Zara Deutschland · Ersparnis 26,96 €",
  "Открыть раздел костюмов ↗": "Anzugbereich öffnen ↗",
  "Источник проверки": "Quelle der Prüfung",
  "Пиджак найден по прямой ссылке, присланной пользователем. Обе позиции также отображаются в официальном немецком разделе костюмов Zara. Перед покупкой проверь актуальную цену, размер и наличие на сайте магазина.": "Der Blazer wurde über einen direkten Link gefunden, den der Nutzer bereitgestellt hat. Beide Artikel werden auch im offiziellen deutschen Anzugbereich von Zara angezeigt. Bitte prüfen Sie vor dem Kauf Preis, Größe und Verfügbarkeit im Shop.",
  "Мужские клетчатые пиджаки ↗": "Karierte Herrenblazer ↗",
  "Мужские костюмы ↗": "Herrenanzüge ↗",
  "О полноте списка.": "Zum Umfang der Auswahl.",
  "Zara показывает динамический ассортимент. Это все найденные и подтверждённые в этой проверке позиции выше 50%, а не гарантия, что других распродажных товаров на сайте нет. Прямые карточки и категории необходимо перепроверять при следующем обновлении.": "Zara zeigt ein dynamisches Sortiment. Dies sind alle bei dieser Prüfung gefundenen und bestätigten Artikel mit mehr als 50 % Rabatt. Es ist keine Aussage, dass es im Shop keine weiteren Sale-Artikel gibt. Produktseiten und Kategorien müssen bei der nächsten Aktualisierung erneut geprüft werden.",
  "Вернуться на главную": "Zurück zur Startseite",
  "Товары Lidl со скидкой выше 50%": "Lidl-Artikel mit mehr als 50 % Rabatt",
  "Подборка товаров Lidl Germany, у которых в доступных официальных карточках указана скидка строго больше 50%.": "Auswahl von Lidl-Artikeln, für die auf den verfügbaren offiziellen Produktseiten ein Rabatt von mehr als 50 % angegeben ist.",
  "Найдено 9 товарных карточек со скидкой от 55% до 77%": "9 Produktkarten mit 55 % bis 77 % Rabatt gefunden",
  "Цены собраны по официальным карточкам Lidl.de и результатам каталога, доступным при проверке 7 декабря 2026 года. Перед покупкой проверьте наличие, размер, цвет и цену на странице товара.": "Die Preise stammen aus offiziellen Produktseiten und Katalogergebnissen von Lidl.de, die am 7. Dezember 2026 verfügbar waren. Bitte prüfen Sie vor dem Kauf Verfügbarkeit, Größe, Farbe und Preis auf der Produktseite.",
  "Весь Supersale Lidl ↗": "Gesamten Lidl-Supersale öffnen ↗",
  "Женские спортивные брюки / юбка": "Damen-Sweathose / Sweatrock",
  "Артикул 100405163 · скидка по карточке Lidl": "Artikelnummer 100405163 · Rabatt laut Lidl-Produktseite",
  "Открыть товар в Lidl ↗": "Artikel bei Lidl ansehen ↗",
  "Набор из двух мисок с крышками и венчиком": "Set mit zwei Schüsseln, Deckeln und Schneebesen",
  "Артикул 100384018 · скидка по карточке Lidl": "Artikelnummer 100384018 · Rabatt laut Lidl-Produktseite",
  "Флизелиновые обои под покраску, рулон 18,75 м²": "Renoviervlies zum Überstreichen, Rolle 18,75 m²",
  "Артикул 100406110 · скидка по карточке Lidl": "Artikelnummer 100406110 · Rabatt laut Lidl-Produktseite",
  "Женский тонкий трикотажный кардиган": "Damen-Feinstrickcardigan",
  "Артикул 100409777 · скидка по карточке Lidl": "Artikelnummer 100409777 · Rabatt laut Lidl-Produktseite",
  "Женский жилет из мягкого флиса Sherpa": "Damen-Sherpafleece-Weste",
  "Артикул 100409982 · наличие зависит от цвета и размера": "Artikelnummer 100409982 · Verfügbarkeit abhängig von Farbe und Größe",
  "Женская рубашка с длинным рукавом в рубчик": "Damen-Langarmshirt in Rippstruktur",
  "Артикул 100409980 · скидка по карточке Lidl": "Artikelnummer 100409980 · Rabatt laut Lidl-Produktseite",
  "Штора-плиссе с креплением без сверления, цвет Creme, 65 × 130 см": "Klemmfix-Plissee ohne Bohren, Farbe Creme, 65 × 130 cm",
  "Артикул 100313038068 · цена зависит от размера и цвета": "Artikelnummer 100313038068 · Preis abhängig von Größe und Farbe",
  "Коляска для кукол, вариант Lila": "Puppenwagen Trendy, Variante Lila",
  "Артикул 100238275001 · конкретный цветовой вариант": "Artikelnummer 100238275001 · konkrete Farbvariante",
  "Мужские боксеры Nike, упаковка 3 шт.": "Nike Herren-Boxershorts, 3er-Pack",
  "Артикул 100408427 · размеры M–XL в карточке товара": "Artikelnummer 100408427 · Größen M–XL auf der Produktseite",
  "Как читать этот список": "So lesen Sie diese Übersicht",
  "Показаны карточки, где официальная страница Lidl указывает старую цену, новую цену и скидку больше 50%. Некоторые товары и размеры могут закончиться; карточка товара — единственный источник актуального наличия и цены.": "Aufgeführt werden Produktseiten, auf denen Lidl einen alten Preis, einen aktuellen Preis und mehr als 50 % Rabatt ausweist. Einige Artikel oder Größen können ausverkauft sein. Die Produktseite des Händlers ist die maßgebliche Quelle für aktuelle Verfügbarkeit und Preise.",
  "В онлайн-магазине Lidl.de заказы принимаются для доставки по адресу в Германии. См.": "Im Lidl-Onlineshop werden Bestellungen zur Lieferung an eine Adresse in Deutschland angenommen. Siehe",
  "условия доставки Lidl ↗": "Lidl-Lieferbedingungen ↗",
  "О полноте каталога.": "Zum Umfang des Katalogs.",
  "В Supersale Lidl отображается несколько тысяч товаров, а выдача подгружает их партиями. Эта страница включает все позиции со скидкой более 50%, которые удалось подтвердить в доступных карточках и категориях при этой проверке, но не гарантирует полный экспорт всех страниц и размеров. Акционные цены и наличие нужно перепроверять перед покупкой.": "Im Lidl-Supersale werden mehrere Tausend Artikel angezeigt, die Ergebnisse werden portionsweise nachgeladen. Diese Seite enthält alle Artikel mit mehr als 50 % Rabatt, die bei dieser Prüfung in den verfügbaren Produktseiten und Kategorien bestätigt werden konnten. Sie ist kein vollständiger Export aller Seiten und Größen. Aktionspreise und Verfügbarkeit müssen vor dem Kauf erneut geprüft werden.",
  "Источники:": "Quellen:",
  "и прямые карточки Lidl, привязанные к каждому товару.": "sowie die direkt verlinkten Lidl-Produktseiten zu den einzelnen Artikeln.",
  "Смартфоны, компьютеры, телевизоры, аудио и бытовая техника.": "Smartphones, Computer, Fernseher, Audio- und Haushaltsgeräte.",
  "Где смотреть скидки": "Wo Sie Angebote finden",
  "Ссылки ведут непосредственно на официальные страницы предложений и акций магазина. Товары, цены, размеры и сроки действия скидок меняются на стороне продавца.": "Die Links führen direkt zu den offiziellen Angebots- und Aktionsseiten des Händlers. Produkte, Preise, Größen und Aktionszeiträume können sich beim Händler ändern.",
  "Текущие предложения и акции": "Aktuelle Angebote und Aktionen",
  "Официальная страница скидок MEDIAMARKT ↗": "Offizielle MEDIAMARKT-Angebotsseite ↗",
  "Открыть раздел на сайте магазина ↗": "Bereich im Shop öffnen ↗",
  "Техника по категориям": "Technik nach Kategorien",
  "Подтверждённые товары MediaMarkt со скидкой больше 50%": "Bestätigte MediaMarkt-Artikel mit mehr als 50 % Rabatt",
  "10 найденных товарных карточек из публичных актуальных выдач стиральных и сушильных машин MediaMarkt. Включены только позиции с опубликованными UVP, текущей ценой и скидкой строго выше 50%.": "10 Produktkarten aus den öffentlich zugänglichen aktuellen Ergebnissen für Waschmaschinen und Trockner von MediaMarkt. Enthalten sind nur Artikel mit ausgewiesener UVP, aktuellem Preis und mehr als 50 % Rabatt.",
  "Товар — прямая ссылка": "Produkt – direkter Link",
  "Наличие / условия": "Verfügbarkeit / Bedingungen",
  "Цена из текущей выдачи MediaMarkt; наличие зависит от региона": "Preis aus den aktuellen MediaMarkt-Ergebnissen; Verfügbarkeit abhängig von der Region",
  "Проверь цену после выбора доставки или магазина": "Preis nach Auswahl der Lieferung oder des Marktes prüfen",
  "Xmas Deal; наличие зависит от региона": "Xmas Deal; Verfügbarkeit abhängig von der Region",
  "В текущей выдаче показана доставка 8–14 декабря": "In den aktuellen Ergebnissen wird eine Lieferung vom 8. bis 14. Dezember angezeigt",
  "Цена из предложения MediaMarkt; сверь в карточке": "Preis aus dem MediaMarkt-Angebot; bitte auf der Produktseite prüfen",
  "Наличие может зависеть от почтового индекса": "Verfügbarkeit kann von der Postleitzahl abhängen",
  "Наличие и доставка зависят от региона": "Verfügbarkeit und Lieferung hängen von der Region ab",
  "Цена из актуальной выдачи марки Siemens": "Preis aus den aktuellen Siemens-Angeboten",
  "Это найденные предложения из публичной выдачи стиральных и сушильных машин, не полный экспорт всех категорий MediaMarkt. Для некоторых моделей цена зависит от выбранного региона, продавца и доставки. Перед заказом сверяй окончательную цену в прямой карточке.": "Dies sind gefundene Angebote aus den öffentlich zugänglichen Ergebnissen für Waschmaschinen und Trockner, kein vollständiger Export aller MediaMarkt-Kategorien. Bei einigen Modellen hängt der Preis von Region, Verkäufer und Lieferung ab. Bitte prüfen Sie den Endpreis vor der Bestellung direkt auf der Produktseite.",
  "Проверено: 7 декабря 2026 года. Включены только предложения со скидкой строго выше 50%.": "Geprüft am 7. Dezember 2026. Enthalten sind ausschließlich Angebote mit mehr als 50 % Rabatt.",
  "цены и наличие на технику меняются часто. Таблица содержит найденные и проверенные товарные карточки с прямыми ссылками; это не автоматическая выгрузка полного ассортимента магазина. Проверь окончательную цену, доставку и наличие перед заказом.": "Preise und Verfügbarkeit von Technik ändern sich häufig. Die Tabelle enthält gefundene und geprüfte Produktkarten mit direkten Links; sie ist kein automatischer Export des gesamten Sortiments. Bitte prüfen Sie Endpreis, Lieferung und Verfügbarkeit vor der Bestellung.",
  "Компьютеры, смартфоны, телевизоры, аудио и бытовая техника.": "Computer, Smartphones, Fernseher, Audio- und Haushaltsgeräte.",
  "Официальная страница скидок SATURN ↗": "Offizielle SATURN-Angebotsseite ↗",
  "Wochendeals и Technik Highlights": "Wochendeals und Technik-Highlights",
  "Товары по категориям": "Produkte nach Kategorien",
  "Подтверждённые товары Saturn со скидкой больше 50%": "Bestätigte Saturn-Artikel mit mehr als 50 % Rabatt",
  "3 товарные карточки из текущей публичной выдачи стиральных машин Saturn.": "3 Produktkarten aus den aktuellen öffentlich zugänglichen Saturn-Ergebnissen für Waschmaschinen.",
  "Продавец и отправитель Rotcom; доставка 9–11 декабря по выдаче": "Verkäufer und Versender: Rotcom; laut Suchergebnis Lieferung vom 9. bis 11. Dezember",
  "Доставка зависит от наличия и региона": "Lieferung abhängig von Verfügbarkeit und Region",
  "Доставка по отображённой выдаче 11–15 декабря": "Laut angezeigtem Ergebnis Lieferung vom 11. bis 15. Dezember",
  "Скидки и цены взяты из публичной категории Saturn. Для Bauknecht указан сторонний продавец Rotcom: проверь продавца, доставку и условия возврата до заказа. Категория содержит больше моделей, но не все доступные товары можно проверить по открытой выдаче.": "Rabatte und Preise stammen aus der öffentlichen Saturn-Kategorie. Für Bauknecht ist der Drittanbieter Rotcom angegeben. Bitte prüfen Sie Verkäufer, Lieferung und Rückgabebedingungen vor der Bestellung. Die Kategorie enthält weitere Modelle, aber nicht alle verfügbaren Artikel lassen sich anhand der offenen Ergebnisse verifizieren.",
  "Ноутбуки, мониторы, ПК, комплектующие, смартфоны и Smart Home.": "Notebooks, Monitore, PCs, Komponenten, Smartphones und Smart Home.",
  "Официальная страница скидок NOTEBOOKSBILLIGER.DE ↗": "Offizielle NOTEBOOKSBILLIGER.DE-Angebotsseite ↗",
  "Angebote der Woche": "Angebote der Woche",
  "Outlet / Restposten": "Outlet / Restposten",
  "Товары notebooksbilliger.de со скидкой больше 50%": "notebooksbilliger.de-Artikel mit mehr als 50 % Rabatt",
  "На момент проверки не найдено публично подтверждённых товаров с такой скидкой.": "Zum Zeitpunkt der Prüfung wurden keine öffentlich bestätigten Artikel mit einem solchen Rabatt gefunden.",
  "В открытой выдаче notebooksbilliger.de нашлись предложения со скидками до 42%; отдельная позиция с ровно 50% не проходит условие «больше 50%». Старые кампании Black Week уже завершились, поэтому я их не выдаю за действующие.": "In den offenen Ergebnissen von notebooksbilliger.de wurden Angebote mit bis zu 42 % Rabatt gefunden. Ein Artikel mit genau 50 % erfüllt die Bedingung „mehr als 50 %“ nicht. Frühere Black-Week-Aktionen sind beendet und werden daher nicht als aktuell dargestellt.",
  "Текущие акции notebooksbilliger.de ↗": "Aktuelle notebooksbilliger.de-Aktionen ↗",
  "Campus-программа ↗": "Campus-Programm ↗",
  "Это не утверждение, что в полном каталоге NBB нет более крупных скидок: сайт подгружает товары постранично, а часть предложений находится в специальных программах и Outlet. Здесь показан только результат текущей публичной проверки.": "Dies bedeutet nicht, dass es im gesamten NBB-Sortiment keine höheren Rabatte gibt. Die Website lädt Artikel seitenweise; einige Angebote befinden sich in Sonderprogrammen und im Outlet. Hier wird nur das Ergebnis der aktuellen öffentlichen Prüfung dargestellt.",
  "Порог отбора — строго больше 50%.": "Auswahlgrenze: strikt mehr als 50 % Rabatt.",
  "CYBERPORT — скидки от 50%": "CYBERPORT – Rabatte ab 50 %",
  "Только товары, у которых Cyberport подтверждает скидку не менее 50% от UVP. Цены и наличие проверяются по карточке каждого товара.": "Enthalten sind nur Artikel, bei denen Cyberport einen Rabatt von mindestens 50 % gegenüber der UVP ausweist. Preise und Verfügbarkeit sind auf der jeweiligen Produktseite zu prüfen.",
  "Источники скидок": "Quellen für Angebote",
  "Сборщик проверяет публичные разделы акций и распродаж CYBERPORT, затем сверяет процент и обе цены в карточке товара.": "Der Sammler prüft öffentliche Aktions- und Sale-Bereiche von CYBERPORT und gleicht anschließend Rabatt und beide Preise mit der Produktseite ab.",
  "Еженедельные предложения ↗": "Wöchentliche Angebote ↗",
  "Все текущие акции ↗": "Alle aktuellen Aktionen ↗",
  "Ноутбуки ↗": "Notebooks ↗",
  "Компьютеры ↗": "Computer ↗",
  "Смартфоны и планшеты ↗": "Smartphones und Tablets ↗",
  "Уценённые товары ↗": "Restposten ↗",
  "Все найденные товары со скидкой 50% и выше": "Alle gefundenen Artikel mit mindestens 50 % Rabatt",
  "Загружаю дату последней проверки…": "Datum der letzten Prüfung wird geladen …",
  "Проверяю каталог…": "Katalog wird geprüft …",
  "Загружаю проверенные товары CYBERPORT…": "Geprüfte CYBERPORT-Artikel werden geladen …",
  "Как считаем скидку:": "So berechnen wir den Rabatt:",
  "товар попадает в каталог, только если на его официальной карточке CYBERPORT есть значок скидки −50% или больше, старая цена UVP и текущая цена. Одна лишь надпись «Sale» не считается подтверждением скидки. Ассортимент и цены магазина меняются; перед заказом проверь наличие и итоговую стоимость.": "Ein Artikel wird nur dann aufgenommen, wenn die offizielle CYBERPORT-Produktseite einen Rabatt von mindestens 50 %, die UVP und den aktuellen Preis ausweist. Die bloße Kennzeichnung „Sale“ gilt nicht als Nachweis eines bestimmten Rabatts. Sortiment und Preise ändern sich; bitte prüfen Sie Verfügbarkeit und Endpreis vor der Bestellung.",
  "Комплектующие, игровые ПК, ноутбуки, периферия, TV & Audio и Smart Home.": "Komponenten, Gaming-PCs, Notebooks, Peripherie, TV & Audio und Smart Home.",
  "Официальная страница скидок ALTERNATE ↗": "Offizielle ALTERNATE-Angebotsseite ↗",
  "TagesDeals": "TagesDeals",
  "Refurbished и Outlet": "Refurbished und Outlet",
  "Hardware и Gaming": "Hardware und Gaming",
  "Подтверждённые товары ALTERNATE со скидкой больше 50%": "Bestätigte ALTERNATE-Artikel mit mehr als 50 % Rabatt",
  "2 корпуса из текущей категории Sharkoon ALTERNATE, для которых подтверждены отдельные товарные карточки и цены.": "2 Gehäuse aus der aktuellen Sharkoon-Kategorie von ALTERNATE, deren Produktseiten und Preise bestätigt wurden.",
  "В категории отмечен как Sofort verfügbar": "In der Kategorie als „Sofort verfügbar“ gekennzeichnet",
  "В текущей категории Sharkoon ALTERNATE это найденные позиции, где скидка превышает 50%. Другие корпуса из той же выдачи имели меньшие скидки либо уже завершившиеся акции и поэтому исключены.": "Dies sind die in der aktuellen Sharkoon-Kategorie von ALTERNATE gefundenen Artikel mit mehr als 50 % Rabatt. Andere Gehäuse aus denselben Ergebnissen hatten geringere Rabatte oder bereits beendete Aktionen und wurden deshalb nicht aufgenommen.",
  "Кампании со скидками выше 50%": "Kampagnen mit beworbenen Rabatten über 50 %",
  "Подборка текущих публично отображаемых кампаний Lounge by Zalando с максимальной заявленной скидкой больше 50%.": "Auswahl der derzeit öffentlich angezeigten Kampagnen von Lounge by Zalando mit einem beworbenen Maximalrabatt von mehr als 50 %.",
  "11 публичных кампаний с максимальной скидкой выше 50%": "11 öffentliche Kampagnen mit einem beworbenen Maximalrabatt über 50 %",
  "Проверено 7 декабря 2026 года по публичному списку «Tägliche Schnäppchen» на официальной странице всех брендов. Это максимальная скидка внутри кампании («bis zu»), а не размер скидки на каждый товар.": "Geprüft am 7. Dezember 2026 anhand der öffentlichen Liste „Tägliche Schnäppchen“ auf der offiziellen Markenseite. Angegeben ist der höchste Rabatt innerhalb einer Kampagne („bis zu“), nicht der Rabatt jedes einzelnen Artikels.",
  "Lounge by Zalando — закрытый магазин для участников. Для просмотра самих товаров, вариантов, цен и наличия требуется бесплатная регистрация или вход. В опубликованных условиях прямо сказано, что предложения доступны членам сообщества после авторизации.": "Lounge by Zalando ist ein geschlossener Mitglieder-Shop. Für Produktdetails, Varianten, Preise und Verfügbarkeit ist eine kostenlose Registrierung oder Anmeldung erforderlich. Laut veröffentlichten Bedingungen sind die Angebote nach dem Login für Mitglieder verfügbar.",
  "Открыть все кампании ↗": "Alle Kampagnen öffnen ↗",
  "Войти / зарегистрироваться ↗": "Anmelden / registrieren ↗",
  "до −80%": "bis zu −80 %",
  "Одежда streetwear · максимальная скидка, указанная Lounge": "Streetwear · höchster von Lounge angegebener Rabatt",
  "Найти кампанию на Lounge ↗": "Kampagne bei Lounge finden ↗",
  "Спортивная одежда, обувь и аксессуары": "Sportbekleidung, Schuhe und Accessoires",
  "Страница Under Armour ↗": "Under Armour-Seite ↗",
  "до −60%": "bis zu −60 %",
  "Техника и кухонные товары": "Technik und Küchenartikel",
  "Обувь и аксессуары": "Schuhe und Accessoires",
  "Страница bugatti ↗": "bugatti-Seite ↗",
  "до −65%": "bis zu −65 %",
  "Товары для дома и текстиль": "Wohnartikel und Heimtextilien",
  "до −77%": "bis zu −77 %",
  "Спортивная обувь и одежда": "Sportschuhe und Sportbekleidung",
  "Страница Diadora ↗": "Diadora-Seite ↗",
  "до −76%": "bis zu −76 %",
  "Женская и мужская одежда": "Damen- und Herrenbekleidung",
  "до −75%": "bis zu −75 %",
  "Посуда и товары для дома": "Geschirr und Haushaltswaren",
  "до −79%": "bis zu −79 %",
  "Страница Marc O’Polo ↗": "Marc O’Polo-Seite ↗",
  "Streetwear, обувь и аксессуары": "Streetwear, Schuhe und Accessoires",
  "Одежда и повседневные образы": "Bekleidung und Alltagslooks",
  "Почему здесь пока нет списка отдельных товаров": "Warum hier noch keine einzelnen Produkte aufgeführt sind",
  "Публичная часть Zalando Lounge показывает бренды и верхнюю границу скидки по кампании, но не показывает полные карточки с артикулом, обычной и текущей ценой без входа. На сайте заявлено более 2 500 брендов и более 54 000 позиций; кампании обновляются регулярно, а остатки ограничены.": "Der öffentliche Bereich von Zalando Lounge zeigt Marken und den maximal beworbenen Kampagnenrabatt, jedoch ohne Anmeldung keine vollständigen Produktkarten mit Artikelnummer, ursprünglichem und aktuellem Preis. Laut Website gibt es mehr als 2.500 Marken und über 54.000 Artikel. Kampagnen werden regelmäßig aktualisiert, Bestände sind begrenzt.",
  "Поэтому эти 11 строк — именно публичные кампании, у которых рекламируемый максимум превышает 50%. Это не обещание, что каждый товар в них имеет скидку больше 50%, и не полный выгруженный список всех SKU.": "Diese 11 Einträge sind daher öffentliche Kampagnen, deren beworbener Maximalrabatt über 50 % liegt. Das bedeutet nicht, dass jeder Artikel darin mehr als 50 % reduziert ist. Es handelt sich auch nicht um einen vollständigen Export aller Artikelnummern.",
  "Дата проверки:": "Prüfdatum:",
  "7 декабря 2026 года. Кампании могут завершиться или сменить скидку раньше следующей проверки. Для персонального каталога всех отдельных товаров нужны доступ к авторизованной учётной записи Lounge by Zalando и отдельный сбор карточек после входа.": "7. Dezember 2026. Kampagnen können vor der nächsten Prüfung enden oder ihre Rabatte ändern. Für einen vollständigen Produktkatalog wäre der Zugang zu einem angemeldeten Lounge-by-Zalando-Konto sowie eine separate Erfassung der Produktseiten nach dem Login erforderlich.",
  "ЗАКРЫТЫЙ РУЧНОЙ ДОСТУП": "GESCHÜTZTER ADMIN-ZUGANG",
  "Администрирование каталога": "Katalogverwaltung",
  "Управление ручной проверкой источников вынесено в GitHub. Вход и разрешение на запуск проверяются самим GitHub, а не кодом публичной страницы.": "Die manuelle Quellenprüfung wird über GitHub verwaltet. Anmeldung und Startberechtigung werden von GitHub geprüft, nicht durch den Code dieser öffentlichen Seite.",
  "Вход администратора": "Administrator-Anmeldung",
  "Используйте GitHub-аккаунт владельца репозитория": "Verwenden Sie das GitHub-Konto des Repository-Inhabers",
  "На этой странице пароль вводить не нужно.": "Auf dieser Seite muss kein Passwort eingegeben werden.",
  "Войти через GitHub": "Mit GitHub anmelden",
  "GitHub проверит ваш аккаунт и вернёт к панели запуска.": "GitHub überprüft Ihr Konto und leitet Sie zurück zur Startansicht.",
  "Запустить проверку": "Prüfung starten",
  "На странице GitHub Actions нажмите": "Klicken Sie auf der GitHub-Actions-Seite auf",
  "и подтвердите запуск.": "und bestätigen Sie den Start.",
  "Открыть запуск проверки ↗": "Prüflauf öffnen ↗",
  "Что делает текущая проверка": "Was die aktuelle Prüfung macht",
  "Проверяет доступность официальных страниц тринадцати магазинов, включая пять магазинов техники: MediaMarkt, Saturn, notebooksbilliger.de, Cyberport и ALTERNATE, и обновляет отчёт": "Sie prüft die technische Erreichbarkeit der offiziellen Seiten von 13 Shops, darunter fünf Technik-Händler: MediaMarkt, Saturn, notebooksbilliger.de, Cyberport und ALTERNATE, und aktualisiert den Bericht",
  "Проверка запускается вручную из GitHub Actions или автоматически по расписанию.": "Die Prüfung kann manuell über GitHub Actions oder automatisch nach Zeitplan gestartet werden.",
  "сейчас это не обновление товарных таблиц, цен и ассортимента на страницах магазинов. Для полноценного обновления цен и товарных карточек нужно отдельно настроить получение данных по каждому магазину; H&M и adidas в текущем окружении отвечают отказом 403.": "Derzeit werden dadurch keine Produkttabellen, Preise oder Sortimente auf den Shop-Seiten aktualisiert. Für eine vollständige Aktualisierung müssen die Datenquellen für jeden Shop separat eingerichtet werden. H&M und adidas antworten in der aktuellen Umgebung mit HTTP 403.",
  "Защита запуска": "Schutz des Starts",
  "Ручной запуск workflow разрешён только аккаунту": "Der manuelle Start des Workflows ist nur für das Konto",
  "Если другой пользователь каким-либо образом откроет страницу запуска или получит права на просмотр workflow, задание проверки всё равно не выполнится под его аккаунтом.": "Selbst wenn ein anderer Nutzer die Workflow-Seite öffnet oder Einsicht erhält, wird die Prüfung nicht unter dessen Konto ausgeführt.",
  "Автоматические проверки по расписанию и служебные запуски после изменения workflow сохраняются.": "Geplante automatische Prüfungen und technische Läufe nach Workflow-Änderungen bleiben aktiviert.",
  "Вернуться на сайт": "Zurück zur Website",
  "Каталог скидок ·": "Angebotsverzeichnis ·",
  "Открыть каталог": "Katalog öffnen",
  "Открыть товар ↗": "Produkt ansehen ↗",
  "Открыть товар": "Produkt ansehen",
  "Проверено:": "Geprüft:",
  "Вернуться к списку категорий": "Zurück zur Kategorienübersicht",
  "Проверка ещё не запускалась.": "Die Prüfung wurde noch nicht ausgeführt.",
  "Страница отвечает": "Website erreichbar",
  "Автопроверка ограничена": "Automatischer Zugriff eingeschränkt",
  "Нужна ручная проверка": "Manuelle Prüfung erforderlich",
  "Временная ошибка сервера": "Vorübergehender Serverfehler",
  "Истекло время ожидания": "Zeitüberschreitung",
  "Сетевая ошибка проверки": "Netzwerkfehler bei der Prüfung",
  "Не удалось подтвердить доступность": "Erreichbarkeit nicht bestätigt",
  "Ошибка доступа": "Zugriff durch automatisierte Prüfung blockiert",
  "Не удалось загрузить отчёт. Возможно, проверка ещё не запускалась.": "Der Prüfbericht konnte nicht geladen werden. Möglicherweise wurde die Prüfung noch nicht ausgeführt.",
  "Проверка ещё не запускалась. Нажмите «Запустить проверку».": "Die Prüfung wurde noch nicht gestartet. Klicken Sie auf „Prüfung starten“.",
  "👕 Одежда, обувь и спорт": "👕 Mode, Schuhe & Sport",
  "💻 Электроника и техника": "💻 Elektronik & Technik",
  "🏠 Дом, товары и супермаркет": "🏠 Wohnen, Alltag & Supermarkt",
  "Sharkoon M30 RGB — корпус ATX, чёрный": "Sharkoon M30 RGB – ATX-Gehäuse, Schwarz",
  "Sharkoon Rebel C80M RGB — корпус ATX, чёрный": "Sharkoon Rebel C80M RGB – ATX-Gehäuse, Schwarz",
  "AEG LR6F5E495 — стиральная машина, 9 кг": "AEG LR6F5E495 – Waschmaschine, 9 kg",
  "Samsung WW90FG3M05AWEG — стиральная машина, 9 кг": "Samsung WW90FG3M05AWEG – Waschmaschine, 9 kg",
  "Samsung WW8ET4048CE/EG — стиральная машина, 8 кг": "Samsung WW8ET4048CE/EG – Waschmaschine, 8 kg",
  "Siemens WQ43G2D0EM iQ500 — сушильная машина, 9 кг": "Siemens WQ43G2D0EM iQ500 – Wäschetrockner, 9 kg",
  "Bosch WQG235D00 — сушильная машина, 8 кг": "Bosch WQG235D00 – Wäschetrockner, 8 kg",
  "Hisense DH5S102BW — сушильная машина, 10 кг": "Hisense DH5S102BW – Wäschetrockner, 10 kg",
  "Samsung DV90DG52A0TEEG — сушильная машина, 9 кг": "Samsung DV90DG52A0TEEG – Wäschetrockner, 9 kg",
  "Siemens WQ45G2D00 iQ500 — сушильная машина, 9 кг": "Siemens WQ45G2D00 iQ500 – Wäschetrockner, 9 kg",
  "Siemens WQ46B2DFCB iQ700 — сушильная машина, 9 кг": "Siemens WQ46B2DFCB iQ700 – Wäschetrockner, 9 kg",
  "Siemens WR47B2C40 iQ700 — сушильная машина, 9 кг": "Siemens WR47B2C40 iQ700 – Wäschetrockner, 9 kg",
  "Наличие и цена зависят от региона": "Verfügbarkeit und Preis sind regionsabhängig",
  "Проверено: 7 декабря 2026 года. Порог отбора — строго больше 50%.": "Geprüft am 7. Dezember 2026. Auswahlgrenze: strikt mehr als 50 % Rabatt.",
  "Wasserdichte LICHTMOMENTE LED-Draht Lichterkette, 2,2 м": "Wasserdichte LICHTMOMENTE LED-Draht-Lichterkette, 2,2 m",
  "BOSCH Serie 2 Readyy’y 2in1 Akku-Staubsauger, C-Ware / неполная комплектация": "BOSCH Serie 2 Readyy’y 2in1 Akku-Staubsauger, C-Ware / unvollständiger Lieferumfang",
  "Bauknecht W8 S6300 A — стиральная машина, 8 кг": "Bauknecht W8 S6300 A – Waschmaschine, 8 kg",
  "Bosch WGG244ZECO Serie 6 — стиральная машина, 9 кг": "Bosch WGG244ZECO Serie 6 – Waschmaschine, 9 kg",
  "PUMA Captain Armband, 12 шт.": "PUMA Captain Armband, 12er-Pack",
  ". Перед покупкой проверьте актуальную цену, скидку и наличие размеров.": ". Bitte prüfen Sie vor dem Kauf den aktuellen Preis, den Rabatt und die verfügbaren Größen.",
  "до −78%": "bis zu −78 %",
  "Войти через GitHub ↗": "Mit GitHub anmelden ↗",
  ". Проверка запускается вручную из GitHub Actions или автоматически по расписанию.": ". Die Prüfung kann manuell über GitHub Actions oder automatisch nach Zeitplan gestartet werden.",
  ". Если другой пользователь каким-либо образом откроет страницу запуска или получит права на просмотр workflow, задание проверки всё равно не выполнится под его аккаунтом.": ". Selbst wenn ein anderer Nutzer die Workflow-Seite öffnet oder Einsicht erhält, wird die Prüfung nicht unter dessen Konto ausgeführt.",
  "Каталог магазинов": "Shop-Katalog",
  "Каталог переехал на": "Der Katalog wurde verschoben auf",
  "главную страницу": "die Startseite",
  ". На этой странице пароль вводить не нужно.": ". Auf dieser Seite muss kein Passwort eingegeben werden."
};
  const originalNodes = new WeakMap();
  const normalize = (value) => String(value || "").replace(/\s+/g, " ").trim();

  function setText(element, lang) {
    if (element.hasAttribute("data-de") && element.hasAttribute("data-ru")) {
      element.textContent = lang === "ru" ? element.getAttribute("data-ru") : element.getAttribute("data-de");
    }
  }

  function translateDynamicText(node, lang) {
    if (!node || node.nodeType !== Node.TEXT_NODE || !node.parentElement) return;
    if (node.parentElement.closest(".i18n-text, .site-language-switch, script, style, noscript, textarea, code, pre")) return;
    if (!originalNodes.has(node)) originalNodes.set(node, node.nodeValue);
    const original = originalNodes.get(node);
    const normalized = normalize(original);
    if (!normalized || !/[А-Яа-яЁё]/.test(normalized)) {
      node.nodeValue = original;
      return;
    }
    const translated = RU_TO_DE[normalized];
    if (lang === "de" && translated) {
      const leading = (original.match(/^\s*/) || [""])[0];
      const trailing = (original.match(/\s*$/) || [""])[0];
      node.nodeValue = leading + translated + trailing;
    } else {
      node.nodeValue = original;
    }
  }

  function addLanguageSwitch() {
    if (document.querySelector(".site-language-switch")) return;
    const root = document.createElement("div");
    root.className = "site-language-switch";
    root.setAttribute("role", "group");
    root.setAttribute("aria-label", "Sprache wählen / Выбрать язык");
    root.innerHTML = '<span class="language-switch-label">Sprache</span><button type="button" data-set-lang="de" aria-label="Deutsch">DE</button><button type="button" data-set-lang="ru" aria-label="Русский">RU</button>';
    root.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-set-lang]");
      if (button) applyLanguage(button.getAttribute("data-set-lang"), true);
    });
    document.body.appendChild(root);
  }

  function addAffiliateNotice() {
    if (document.querySelector('meta[name="robots"][content*="noindex"]')) return;
    if (document.querySelector(".site-affiliate-notice")) return;
    const anchor = document.querySelector(".home-hero, .corso-hero, body > header, section > header");
    if (!anchor) return;
    const box = document.createElement("aside");
    box.className = "site-affiliate-notice";
    box.innerHTML = '<span data-de="Transparenz: sale_de ist ein unabhängiges Informationsangebot und kein Online-Shop. Links, die als „Werbung“ oder „Partnerlink“ gekennzeichnet sind, können eine Provision auslösen. Für Käufer entstehen dadurch keine Mehrkosten; der Kauf erfolgt direkt beim Händler." data-ru="Прозрачность: sale_de — независимый информационный каталог, а не интернет-магазин. Ссылки с пометкой «Реклама» или «Партнёрская ссылка» могут приносить нам комиссию. Для покупателя цена не увеличивается; покупка оформляется непосредственно у продавца.">Transparenz: sale_de ist ein unabhängiges Informationsangebot und kein Online-Shop. Links, die als „Werbung“ oder „Partnerlink“ gekennzeichnet sind, können eine Provision auslösen. Für Käufer entstehen dadurch keine Mehrkosten; der Kauf erfolgt direkt beim Händler.</span>';
    anchor.insertAdjacentElement("afterend", box);
  }

  function addFooterNavigation() {
    if (document.querySelector('meta[name="robots"][content*="noindex"]')) return;
    const footer = document.querySelector("footer, .page-foot");
    if (!footer || footer.querySelector(".site-legal-nav")) return;
    const nav = document.createElement("nav");
    nav.className = "site-legal-nav";
    nav.setAttribute("aria-label", "Rechtliche Informationen und Projektinformationen");
    const links = [
      ["/sale_de/about/", "Über sale_de", "О проекте sale_de"],
      ["/sale_de/methodik/", "Auswahlmethodik", "Методика отбора"],
      ["/sale_de/affiliate-hinweis/", "Werbehinweis", "Реклама и партнёрские ссылки"],
      ["/sale_de/kontakt/", "Kontakt", "Контакты"],
      ["/sale_de/datenschutz/", "Datenschutz", "Конфиденциальность"],
      ["/sale_de/impressum/", "Impressum", "Выходные данные"]
    ];
    nav.innerHTML = links.map(([url, de, ru]) =>
      '<a href="' + url + '"><span data-de="' + de + '" data-ru="' + ru + '">' + de + '</span></a>'
    ).join("");
    footer.appendChild(nav);
  }

  function applyLanguage(lang, remember) {
    const selected = lang === "ru" ? "ru" : "de";
    document.documentElement.lang = selected;
    document.querySelectorAll(".i18n-text, [data-i18n-de][data-i18n-ru], [data-de][data-ru]").forEach((el) => {
      const de = el.getAttribute("data-de") || el.getAttribute("data-i18n-de");
      const ru = el.getAttribute("data-ru") || el.getAttribute("data-i18n-ru");
      if (de !== null && ru !== null) el.textContent = selected === "ru" ? ru : de;
    });
    const title = document.querySelector("title[data-ru-title]");
    if (title) document.title = selected === "ru" ? title.getAttribute("data-ru-title") : title.getAttribute("data-de-title") || title.textContent;
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) translateDynamicText(node, selected);
    document.querySelectorAll(".site-language-switch button").forEach((button) => {
      const active = button.getAttribute("data-set-lang") === selected;
      button.setAttribute("aria-pressed", active ? "true" : "false");
      button.classList.toggle("active", active);
    });
    const label = document.querySelector(".language-switch-label");
    if (label) label.textContent = selected === "ru" ? "Язык" : "Sprache";
    if (remember) {
      try { localStorage.setItem("sale_de_language", selected); } catch (_) {}
    }
  }

  function init() {
    addLanguageSwitch();
    addAffiliateNotice();
    addFooterNavigation();
    let preferred = "de";
    try {
      const saved = localStorage.getItem("sale_de_language");
      if (saved === "ru" || saved === "de") preferred = saved;
    } catch (_) {}
    applyLanguage(preferred, false);
    const observer = new MutationObserver((records) => {
      const lang = document.documentElement.lang === "ru" ? "ru" : "de";
      records.forEach((record) => {
        record.addedNodes.forEach((added) => {
          if (added.nodeType === Node.TEXT_NODE) translateDynamicText(added, lang);
          else if (added.nodeType === Node.ELEMENT_NODE) {
            const walker = document.createTreeWalker(added, NodeFilter.SHOW_TEXT);
            let node;
            while ((node = walker.nextNode())) translateDynamicText(node, lang);
            added.querySelectorAll(".i18n-text, [data-i18n-de][data-i18n-ru], [data-de][data-ru]").forEach((el) => {
              const de = el.getAttribute("data-de") || el.getAttribute("data-i18n-de");
              const ru = el.getAttribute("data-ru") || el.getAttribute("data-i18n-ru");
              if (de !== null && ru !== null) el.textContent = lang === "ru" ? ru : de;
            });
          }
        });
      });
    });
    observer.observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init, { once: true });
  else init();
  window.saleDeSetLanguage = (lang) => applyLanguage(lang, true);
})();
