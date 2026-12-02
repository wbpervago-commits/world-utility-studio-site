from django.core.management.base import BaseCommand
from directory.models import Material


CATEGORIES = [
    ("ENE", "Нефть и газ"),
    ("MET", "Металлы"),
    ("MIN", "Минералы и горное сырьё"),
    ("AGR", "Сельскохозяйственное сырьё"),
    ("FOR", "Лес и древесное сырьё"),
    ("IND", "Промышленное сырьё"),
    ("REC", "Вторичное сырьё"),
]

ITEMS = {
    "ENE": [
        ("CRUDE", "Сырая нефть", "Crude oil", "Нефть; crude petroleum"),
        ("LIGHT-CRUDE", "Лёгкая нефть", "Light crude oil", "Light sweet crude"),
        ("HEAVY-CRUDE", "Тяжёлая нефть", "Heavy crude oil", "Heavy sour crude"),
        ("CONDENSATE", "Газовый конденсат", "Gas condensate", "Конденсат"),
        ("NATURAL-GAS", "Природный газ", "Natural gas", "Pipeline gas"),
        ("LNG", "Сжиженный природный газ", "Liquefied natural gas", "СПГ"),
        ("LPG", "Сжиженный углеводородный газ", "Liquefied petroleum gas", "СУГ; пропан-бутан"),
        ("DIESEL", "Дизельное топливо", "Diesel fuel", "Дизель"),
        ("GASOLINE", "Бензин", "Gasoline", "Motor gasoline"),
        ("FUEL-OIL", "Мазут", "Fuel oil", "Топочный мазут"),
        ("JET-FUEL", "Авиационное топливо", "Jet fuel", "Керосин"),
        ("NAPHTHA", "Нафта", "Naphtha", "Прямогонный бензин"),
        ("SULFUR", "Сера нефтегазовая", "Sulfur", "Гранулированная сера"),
    ],
    "MET": [
        ("IRON-ORE", "Железная руда", "Iron ore", "Гематит; магнетит"),
        ("IRON-CONCENTRATE", "Железорудный концентрат", "Iron ore concentrate", ""),
        ("COPPER-ORE", "Медная руда", "Copper ore", ""),
        ("COPPER-CONCENTRATE", "Медный концентрат", "Copper concentrate", ""),
        ("COPPER-CATHODE", "Медные катоды", "Copper cathodes", "Катодная медь"),
        ("ALUMINUM", "Алюминий", "Aluminium", "Первичный алюминий"),
        ("BAUXITE", "Бокситы", "Bauxite", ""),
        ("NICKEL", "Никель", "Nickel", "Никелевый концентрат"),
        ("ZINC", "Цинк", "Zinc", ""),
        ("LEAD", "Свинец", "Lead", ""),
        ("LITHIUM", "Литий", "Lithium", "Литиевое сырьё"),
        ("COBALT", "Кобальт", "Cobalt", ""),
        ("TIN", "Олово", "Tin", ""),
        ("MANGANESE", "Марганец", "Manganese", "Марганцевая руда"),
        ("CHROMIUM", "Хром", "Chromium", "Хромит"),
        ("MOLYBDENUM", "Молибден", "Molybdenum", ""),
        ("TUNGSTEN", "Вольфрам", "Tungsten", ""),
        ("TITANIUM", "Титан", "Titanium", "Ильменит; рутил"),
        ("GOLD", "Золото", "Gold", ""),
        ("SILVER", "Серебро", "Silver", ""),
        ("RARE-EARTHS", "Редкоземельные металлы", "Rare earth elements", "РЗЭ"),
        ("PLATINUM", "Платина и металлы платиновой группы", "Platinum group metals", "Палладий; родий"),
    ],
    "MIN": [
        ("COAL", "Уголь", "Coal", "Энергетический; коксующийся"),
        ("PHOSPHATE", "Фосфатное сырьё", "Phosphate rock", "Фосфориты; апатит"),
        ("POTASH", "Калийные соли", "Potash", "Хлорид калия"),
        ("SULFUR", "Сера", "Sulfur", "Комовая; гранулированная"),
        ("SALT", "Соль", "Salt", "Каменная; морская"),
        ("QUARTZ", "Кварц", "Quartz", "Кварцевый песок"),
        ("LIMESTONE", "Известняк", "Limestone", ""),
        ("DOLOMITE", "Доломит", "Dolomite", ""),
        ("GYPSUM", "Гипс", "Gypsum", ""),
        ("KAOLIN", "Каолин", "Kaolin", ""),
        ("GRAPHITE", "Графит", "Graphite", "Природный графит"),
        ("FLUORSPAR", "Флюорит", "Fluorspar", ""),
        ("BARITE", "Барит", "Barite", ""),
        ("FELDSPAR", "Полевой шпат", "Feldspar", ""),
        ("SILICA-SAND", "Кварцевый песок", "Silica sand", ""),
    ],
    "AGR": [
        ("WHEAT", "Пшеница", "Wheat", ""),
        ("CORN", "Кукуруза", "Corn", "Maize"),
        ("BARLEY", "Ячмень", "Barley", ""),
        ("RICE", "Рис", "Rice", ""),
        ("SOYBEAN", "Соя", "Soybeans", ""),
        ("SOY-MEAL", "Соевый шрот", "Soybean meal", ""),
        ("SUNFLOWER-SEED", "Семена подсолнечника", "Sunflower seeds", ""),
        ("SUNFLOWER-OIL", "Подсолнечное масло", "Sunflower oil", ""),
        ("PALM-OIL", "Пальмовое масло", "Palm oil", ""),
        ("SUGAR", "Сахар", "Sugar", "Сахар-сырец; белый сахар"),
        ("COTTON", "Хлопок", "Cotton", "Хлопковое волокно"),
        ("COFFEE", "Кофе", "Coffee", "Зелёный кофе"),
        ("COCOA", "Какао-бобы", "Cocoa beans", ""),
        ("TEA", "Чай", "Tea", ""),
        ("NATURAL-RUBBER", "Натуральный каучук", "Natural rubber", ""),
        ("PEANUT", "Арахис", "Groundnuts", ""),
        ("LENTILS", "Чечевица", "Lentils", ""),
        ("SOY-OIL", "Соевое масло", "Soybean oil", ""),
    ],
    "FOR": [
        ("ROUNDWOOD", "Круглый лес", "Roundwood", "Деловая древесина"),
        ("SAWNWOOD", "Пиломатериалы", "Sawn timber", ""),
        ("WOOD-CHIPS", "Древесная щепа", "Wood chips", ""),
        ("PULP", "Целлюлоза", "Pulp", "Древесная целлюлоза"),
        ("PELLETS", "Древесные пеллеты", "Wood pellets", ""),
        ("PLYWOOD", "Фанера", "Plywood", ""),
        ("MDF", "МДФ и древесные плиты", "MDF and fibreboard", ""),
        ("VENEER", "Шпон", "Veneer", ""),
    ],
    "IND": [
        ("AMMONIA", "Аммиак", "Ammonia", ""),
        ("UREA", "Карбамид", "Urea", ""),
        ("NITRIC-ACID", "Азотная кислота", "Nitric acid", ""),
        ("SULFURIC-ACID", "Серная кислота", "Sulfuric acid", ""),
        ("CAUSTIC-SODA", "Каустическая сода", "Caustic soda", "Гидроксид натрия"),
        ("SODA-ASH", "Кальцинированная сода", "Soda ash", ""),
        ("METHANOL", "Метанол", "Methanol", ""),
        ("ETHANOL", "Этанол", "Ethanol", ""),
        ("ETHYLENE", "Этилен", "Ethylene", ""),
        ("PROPYLENE", "Пропилен", "Propylene", ""),
        ("POLYETHYLENE", "Полиэтилен", "Polyethylene", "PE"),
        ("POLYPROPYLENE", "Полипропилен", "Polypropylene", "PP"),
        ("PVC", "Поливинилхлорид", "Polyvinyl chloride", "ПВХ"),
        ("SYNTHETIC-RUBBER", "Синтетический каучук", "Synthetic rubber", ""),
        ("INDUSTRIAL-GASES", "Промышленные газы", "Industrial gases", "Кислород; азот; аргон"),
    ],
    "REC": [
        ("FERROUS-SCRAP", "Чёрный металлолом", "Ferrous scrap", "Стальной лом"),
        ("NONFERROUS-SCRAP", "Цветной металлолом", "Non-ferrous scrap", "Медный; алюминиевый лом"),
        ("PET-SCRAP", "ПЭТ-отходы", "PET scrap", "ПЭТ-бутылка; флекс"),
        ("PLASTIC-SCRAP", "Пластиковые отходы", "Plastic scrap", "PE; PP; PVC"),
        ("PAPER-SCRAP", "Макулатура", "Recovered paper", ""),
        ("WASTE-RUBBER", "Резиновые отходы", "Waste rubber", "Шины"),
        ("USED-OIL", "Отработанные масла", "Used oil", ""),
        ("BATTERY-SCRAP", "Отработанные аккумуляторы", "Battery scrap", ""),
        ("E-WASTE", "Электронные отходы", "Electronic waste", ""),
        ("GLASS-CULLET", "Стеклобой", "Glass cullet", ""),
    ],
}


class Command(BaseCommand):
    help = "Создаёт базовые категории и позиции классификатора сырья."

    def handle(self, *args, **options):
        created = 0
        for category_code, category_name in CATEGORIES:
            parent, was_created = Material.objects.get_or_create(
                code=category_code,
                defaults={"name": category_name, "name_en": "", "category": category_code},
            )
            created += int(was_created)
            for suffix, name, name_en, aliases in ITEMS.get(category_code, []):
                code = f"{category_code}-{suffix}"
                _, was_created = Material.objects.get_or_create(
                    code=code,
                    defaults={
                        "name": name,
                        "name_en": name_en,
                        "category": category_code,
                        "parent": parent,
                        "aliases": aliases,
                    },
                )
                created += int(was_created)
        self.stdout.write(self.style.SUCCESS(f"Классификатор готов. Новых записей: {created}."))
