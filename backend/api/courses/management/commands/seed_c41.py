from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Python for Data Analysis",
    "slug": "python-for-data-analysis",
    "subtitle": "Turn Raw Data into Business Insights with Pandas and Matplotlib",
    "description": "Python is the tool of choice for data analysis. With Pandas, you can manipulate datasets in minutes. With Matplotlib and Seaborn, you can visualize patterns instantly. This course builds the core data analysis workflow using real datasets.",
    "category_slug": "data-science",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "59.00",
    "duration_hours": 9,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Load, clean, and explore datasets with Pandas",
        "Filter, group, and aggregate data to answer business questions",
        "Create compelling visualizations with Matplotlib and Seaborn",
        "Handle missing data and outliers correctly",
        "Build a complete EDA notebook for any dataset",
    ],
    "status": "published",
    "is_featured": False,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "Pandas — The Spreadsheet That Scales",
        "content": "Pandas DataFrames are like Excel spreadsheets but with the full power of Python. They handle millions of rows instantly and automate everything.",
        "details": {
            "explanation": "import pandas as pd\n\n# Load data\ndf = pd.read_csv('sales.csv')\n\n# Explore\ndf.head()      # first 5 rows\ndf.info()      # column types and nulls\ndf.describe()  # statistics summary\ndf.shape       # (rows, columns)\n\n# Select\ndf['price']           # one column\ndf[['name', 'price']] # multiple columns\ndf[df['price'] > 100] # filter rows\n\n# New column\ndf['total'] = df['price'] * df['quantity']",
            "example": "Business question: 'What is our total revenue by product category?'\ndf.groupby('category')['total'].sum().sort_values(ascending=False)\n\nOne line. In Excel this would be a pivot table taking 5 minutes to build and manually refresh.",
            "whyItMatters": "Pandas processes 1 million rows in seconds. The same operation in Excel would crash or take minutes. For any serious data work, Pandas is non-negotiable.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "Data Cleaning — The 80% of Analysis Nobody Talks About",
        "content": "Real data is messy. Missing values, wrong types, duplicates, inconsistent formatting. Cleaning it correctly determines whether your analysis is trustworthy.",
        "details": {
            "explanation": "Handle missing values:\ndf.isnull().sum()           # count nulls per column\ndf.dropna()                 # drop rows with any null\ndf['col'].fillna(df['col'].median())  # fill with median\ndf['col'].fillna(method='ffill')      # forward fill\n\nFix data types:\ndf['date'] = pd.to_datetime(df['date'])\ndf['price'] = df['price'].astype(float)\n\nRemove duplicates:\ndf.drop_duplicates(inplace=True)\n\nStandardize text:\ndf['country'] = df['country'].str.strip().str.upper()",
            "example": "Real dataset problem: a price column has values like '$1,200.00', 'N/A', and '1200'.\ndf['price'] = df['price'].replace('N/A', None).str.replace('[$,]', '', regex=True).astype(float)\n\nThree transformations. Now the column is usable.",
            "whyItMatters": "Garbage in, garbage out. An analysis built on dirty data produces wrong conclusions. Every decision made from it is potentially harmful.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "GroupBy and Aggregation — Answer Real Business Questions",
        "content": "GroupBy is how you turn raw data into business intelligence. It answers: 'what is the X per Y?' — the most common analytical question in any business.",
        "details": {
            "explanation": "Basic groupby:\ndf.groupby('region')['revenue'].sum()\n\nMultiple aggregations:\ndf.groupby('category').agg({'revenue': 'sum', 'orders': 'count', 'price': 'mean'})\n\nGroupby + filter:\ndf[df['year'] == 2024].groupby('month')['sales'].sum()\n\nGroupby multiple columns:\ndf.groupby(['region', 'category'])['revenue'].sum().reset_index()\n\nRank within groups:\ndf['rank'] = df.groupby('category')['sales'].rank(ascending=False)",
            "example": "E-commerce analysis:\ndf.groupby(['country', 'product_category'])['order_value'].agg(['mean', 'sum', 'count']).sort_values('sum', ascending=False).head(10)\n\nTop 10 country+category combinations by total revenue. What used to require a data warehouse now runs in one line.",
            "whyItMatters": "GroupBy is the engine of business analytics. Every dashboard, report, and KPI is fundamentally a GroupBy with aggregation.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Analyze a Real Dataset",
        "content": "Download the Titanic dataset from Kaggle or use seaborn.load_dataset('titanic'). Answer: (1) survival rate overall, (2) survival rate by gender, (3) survival rate by passenger class, (4) average age by class.",
        "details": {
            "timeLimit": "25 minutes",
            "expectedOutput": "Python code with 4 GroupBy/aggregation queries.\nEach query's result displayed.\nOne sentence interpreting each result: what does this tell you?",
            "instructorTip": "import seaborn as sns\ndf = sns.load_dataset('titanic')\n\nSurvival rate overall: df['survived'].mean()\nBy gender: df.groupby('sex')['survived'].mean()\nBy class: df.groupby('pclass')['survived'].mean()\nAge by class: df.groupby('pclass')['age'].mean()",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Pandas Quiz",
        "content": "You have a DataFrame with a column 'price' that contains some NaN values. You want to replace all NaN values with the median price. Which code is correct?",
        "details": {
            "options": [
                "df['price'] = df['price'].replace(NaN, median)",
                "df['price'].fillna(df['price'].median(), inplace=True)",
                "df.dropna('price')",
                "df['price'] = df['price'].mean()",
            ],
            "correctAnswer": 1,
            "explanation": "fillna() with the column's median is the correct approach. Replacing NaN with None won't work (NaN is a float, not None in pandas). dropna() removes rows. Replacing with mean would also work but median is more robust to outliers.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Visualization — Make Data Speak",
        "content": "Numbers tell. Charts show. Seaborn and Matplotlib turn DataFrames into publication-quality visualizations in 3 lines of code.",
        "details": {
            "explanation": "import matplotlib.pyplot as plt\nimport seaborn as sns\n\n# Distribution\nsns.histplot(df['age'], bins=20)\n\n# Relationship\nsns.scatterplot(x='age', y='fare', data=df, hue='survived')\n\n# Category comparison\nsns.barplot(x='pclass', y='survived', data=df)\n\n# Heatmap (correlation)\nsns.heatmap(df.corr(), annot=True, cmap='coolwarm')\n\n# Always add labels\nplt.title('Survival Rate by Class')\nplt.xlabel('Passenger Class')\nplt.ylabel('Survival Rate')\nplt.tight_layout()\nplt.show()",
            "example": "Correlation heatmap in 2 lines:\nsns.heatmap(df[['price', 'quantity', 'discount', 'profit']].corr(), annot=True)\nplt.show()\n\nShows every relationship between numeric variables instantly. What used to take hours in Excel.",
            "whyItMatters": "Insights not communicated are insights wasted. Visualization is not a final step — it is how you discover patterns and how you persuade stakeholders to act on them.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Visualization Quiz",
        "content": "You want to show the distribution of customer ages in your dataset. Which chart type is most appropriate?",
        "details": {
            "options": ["Bar chart", "Line chart", "Histogram", "Pie chart"],
            "correctAnswer": 2,
            "explanation": "Histogram shows the distribution of a single continuous variable — perfect for age. Bar charts compare categories. Line charts show trends over time. Pie charts show parts of a whole (and are generally overused). sns.histplot(df['age']) is the one-line answer.",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "A Data Insight That Changed a Decision",
        "content": "Describe a time when looking at data changed your mind about something — a business decision, a personal habit, a belief about your audience. What did the data show that your intuition had wrong?",
        "details": {
            "discussionGoal": "Data literacy is ultimately about being willing to be proven wrong by evidence. Sharing a real story where data surprised you models intellectual honesty and builds analytical culture.",
            "followUp": "What dataset do you wish you had for your current work or business? What questions would you ask it? What decisions would it change?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "Build an EDA Notebook",
        "content": "Choose any public dataset (Kaggle, UCI, Seaborn datasets). Build an Exploratory Data Analysis notebook with: data overview, missing value report, 3 GroupBy insights, and 3 visualizations. Write one business recommendation based on what you found.",
        "details": {
            "timeLimit": "45 minutes",
            "expectedOutput": "Jupyter notebook or Python script.\nSections: Load & Overview / Clean / Explore (3 GroupBys) / Visualize (3 charts) / Recommendation.\nThe recommendation must be specific and actionable — not 'improve sales.'",
            "instructorTip": "Best public datasets for this exercise: Titanic (survival analysis), Superstore Sales (business analysis), or load any seaborn built-in dataset.\n\nThe recommendation is the most important part. Data without action is just art.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Dataset Challenge",
        "content": "Play this card for a competitive analysis: everyone gets the same dataset. Each person must find the single most interesting insight and prove it with a visualization. Most insightful finding wins.",
        "details": {
            "usageRule": "The group agrees on one public dataset. Each person has 30 minutes. Post: your insight (one sentence), your supporting chart (image), and your code (paste or link). Others vote on most insightful. Winner explains their analytical approach.",
            "learningEffect": "Same dataset, different insights — this reveals that data analysis is a creative skill, not just a technical one. Seeing how others approach the same data expands your analytical range permanently.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Python for Data Analysis"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        from api.courses.publish_guard import allow_ungated_publish

        with allow_ungated_publish():  # staff-only seed: curated courses are created as published
            return self._handle_seed(*args, **options)

    def _handle_seed(self, *args, **options):
        instructor = (
            User.objects.filter(is_superuser=True).first() or User.objects.first()
        )
        if not instructor:
            self.stderr.write("No users found.")
            return
        slug = COURSE["slug"]
        if Course.objects.filter(slug=slug).exists():
            self.stdout.write(self.style.WARNING(f"Already exists: {COURSE['title']}"))
            return
        cat_slug = COURSE.pop("category_slug")
        category = (
            CourseCategory.objects.filter(slug=cat_slug).first()
            or CourseCategory.objects.filter(parent__isnull=False).first()
        )
        course = Course.objects.create(
            **{k: v for k, v in COURSE.items()},
            category=category,
            instructor=instructor,
            published_at=timezone.now(),
        )
        Card.objects.bulk_create(
            [
                Card(
                    course=course,
                    **{k: v for k, v in c.items() if k != "is_preview"},
                    is_preview=c.get("is_preview", False),
                    is_active=True,
                )
                for c in CARDS
            ]
        )
        course.calculate_totals()
        self._apply_arabic(course)
        COURSE["category_slug"] = cat_slug
        self.stdout.write(
            self.style.SUCCESS(f"Created: {course.title} — {course.total_cards} cards")
        )

    def _apply_arabic(self, course):
        import json
        from pathlib import Path

        ar_file = Path(__file__).parent / "seed_c41_ar.json"
        if not ar_file.exists():
            return 0

        data = json.loads(ar_file.read_text(encoding="utf-8"))
        count = 0

        course_data = data.get("courses", {}).get(course.slug, {})
        for field, value in course_data.items():
            setattr(course, field, value)
            count += 1
        if course_data:
            course.save()

        cards_data = data.get("cards", {}).get(course.slug, {})
        for card_id, card_fields in cards_data.items():
            try:
                card = Card.objects.get(course=course, card_id=card_id)
                for field, value in card_fields.items():
                    setattr(card, field, value)
                    count += 1
                card.save()
            except Card.DoesNotExist:
                pass

        return count
