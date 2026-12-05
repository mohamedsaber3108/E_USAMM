from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from api.courses.models import CourseCategory, Course, Card

User = get_user_model()
COURSE = {
    "title": "Machine Learning for Beginners",
    "slug": "machine-learning-for-beginners",
    "subtitle": "Demystify AI — Build Your First Predictive Model",
    "description": "Machine learning is not magic — it is patterns in data. This course demystifies ML: supervised vs unsupervised learning, how models train, common algorithms, and how to build your first ML pipeline in Python without a PhD.",
    "category_slug": "data-science",
    "difficulty": "intermediate",
    "pricing_type": "one_time",
    "price": "64.00",
    "duration_hours": 8,
    "age_group": "18+",
    "language": "en",
    "learning_outcomes": [
        "Understand supervised vs unsupervised learning",
        "Train and evaluate a classification model",
        "Prevent overfitting with cross-validation",
        "Use scikit-learn to build real ML pipelines",
        "Interpret model results and communicate findings",
    ],
    "status": "published",
    "is_featured": True,
}
CARDS = [
    {
        "card_id": "k1",
        "card_type": "knowledge",
        "title": "What is Machine Learning?",
        "content": "ML is teaching computers to learn from data instead of programming explicit rules. Three words: data, patterns, prediction.",
        "details": {
            "explanation": "Traditional programming: you write rules. Computer applies them.\nML: you provide examples. Computer discovers the rules.\n\nThree types:\nSupervised: labeled data (spam/not spam). Model learns the mapping.\nUnsupervised: unlabeled data. Model finds structure (customer segments).\nReinforcement: agent learns by trial and reward (chess, games).",
            "example": "Email spam filter: 100,000 labeled emails. ML model finds patterns (words, sender, links). Generalizes to new emails it has never seen. You never wrote a single rule about what makes spam.",
            "whyItMatters": "ML powers: Google Search, Netflix recommendations, fraud detection, medical diagnosis, self-driving cars. Every major tech product uses it.",
        },
        "points": 10,
        "order": 1,
        "is_preview": True,
    },
    {
        "card_id": "k2",
        "card_type": "knowledge",
        "title": "The ML Workflow",
        "content": "Every ML project follows the same pipeline. Skipping any step produces unreliable models.",
        "details": {
            "explanation": "1. Define the problem: what are you predicting? What is success?\n2. Collect data: more relevant data > better algorithms\n3. Explore & clean: handle nulls, outliers, feature engineering\n4. Split data: 80% train / 20% test (never test on training data)\n5. Train model: fit the algorithm to training data\n6. Evaluate: accuracy, precision, recall, F1 on test set\n7. Improve: tune hyperparameters, add features, try other algorithms\n8. Deploy: serve predictions in production",
            "example": "Predicting house prices:\n1. Problem: predict sale price from features\n2. Data: 10,000 past sales\n3. Clean: fill missing square footage with median\n4. Split: 8,000 train, 2,000 test\n5. Train: Linear Regression\n6. Evaluate: Mean Absolute Error = $15,000\n7. Improve: add neighborhood feature → MAE drops to $9,000",
            "whyItMatters": "The biggest ML failures (biased models, wrong predictions) happen when steps are skipped — usually data exploration and proper train/test splitting.",
        },
        "points": 10,
        "order": 2,
    },
    {
        "card_id": "k3",
        "card_type": "knowledge",
        "title": "Overfitting vs Underfitting",
        "content": "A model that memorizes training data instead of learning patterns will fail on new data. This is the most common ML mistake.",
        "details": {
            "explanation": "Underfitting: model too simple. Can't capture the pattern. High training error AND high test error. Fix: more complex model, more features.\n\nOverfitting: model too complex. Memorizes noise. Low training error, HIGH test error. Fix: more data, simpler model, regularization, cross-validation.\n\nThe Goldilocks zone: a model that generalizes — learns the true pattern from training data and applies it accurately to unseen data.",
            "example": "Test score prediction:\nUnderfitting: 'Everyone scores 75.' Ignores all features.\nOverfitting: Memorizes every student's exact past scores. Gets 100% on training data. Predicts terribly on new students.\nGood fit: Learns that study hours + sleep + past grades predict scores. 85% accuracy on new students.",
            "whyItMatters": "ML models deployed without cross-validation systematically overestimate their performance. Real-world accuracy is often 20-30% lower than training accuracy for overfit models.",
        },
        "points": 10,
        "order": 3,
    },
    {
        "card_id": "a1",
        "card_type": "action",
        "title": "Train Your First Classifier",
        "content": "Use Python and scikit-learn to train a classifier on the Iris dataset. Split into train/test. Evaluate accuracy. Try two algorithms (Logistic Regression and Decision Tree). Compare results.",
        "details": {
            "timeLimit": "30 minutes",
            "expectedOutput": "Working Python code. Both models trained and evaluated. Accuracy scores for both. One sentence: which performed better and why you think so.",
            "instructorTip": "from sklearn.datasets import load_iris\nfrom sklearn.model_selection import train_test_split\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.metrics import accuracy_score\n\nX, y = load_iris(return_X_y=True)\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)\nmodel = LogisticRegression()\nmodel.fit(X_train, y_train)\nprint(accuracy_score(y_test, model.predict(X_test)))",
        },
        "points": 20,
        "order": 4,
    },
    {
        "card_id": "q1",
        "card_type": "quiz",
        "title": "Overfitting Quiz",
        "content": "Your model gets 99% accuracy on training data but only 62% on test data. What is this called and what should you do?",
        "details": {
            "options": [
                "Underfitting — add more features",
                "Overfitting — simplify the model or add more training data",
                "Good performance — 99% is excellent",
                "Data leakage — re-split your dataset",
            ],
            "correctAnswer": 1,
            "explanation": "This is classic overfitting: the model memorized training data but fails to generalize. Solutions: collect more data, use a simpler model, add regularization (L1/L2), or use cross-validation to select hyperparameters.",
        },
        "points": 15,
        "order": 5,
    },
    {
        "card_id": "k4",
        "card_type": "knowledge",
        "title": "Evaluation Metrics — Beyond Accuracy",
        "content": "Accuracy is misleading when classes are imbalanced. Precision, Recall, and F1 give you the full picture.",
        "details": {
            "explanation": "Accuracy: correct predictions / total predictions. Misleading when imbalanced.\n\nPrecision: of all positive predictions, how many were correct? High precision = few false positives.\n\nRecall: of all actual positives, how many did we catch? High recall = few false negatives.\n\nF1: harmonic mean of precision and recall. Best single metric for imbalanced data.\n\nWhich to optimize depends on the cost of errors:\n- Cancer detection: high recall (missing cancer is worse than false alarm)\n- Spam filter: high precision (blocking real email is worse than missing spam)",
            "example": "Fraud detection — 99.9% of transactions are legitimate.\nDumb model: predict 'not fraud' for everything. Accuracy: 99.9%.\nF1 score: 0. Caught zero fraud.\n\nAccuracy told us this was a great model. F1 revealed it was useless.",
            "whyItMatters": "Deploying a model optimized for the wrong metric causes real damage. Choosing your success metric before training is as important as the algorithm.",
        },
        "points": 10,
        "order": 6,
    },
    {
        "card_id": "q2",
        "card_type": "quiz",
        "title": "Metric Selection Quiz",
        "content": "You are building a medical diagnosis model to detect a rare disease. Missing a case (false negative) has severe consequences. Which metric should you OPTIMIZE for?",
        "details": {
            "options": ["Accuracy", "Precision", "Recall", "F1 Score"],
            "correctAnswer": 2,
            "explanation": "Recall measures how many actual positive cases (disease) the model catches. High recall = few false negatives = fewer missed diagnoses. In medical diagnosis, missing a case is far worse than a false alarm. Optimize recall, even at the cost of more false positives (unnecessary follow-up tests).",
        },
        "points": 15,
        "order": 7,
    },
    {
        "card_id": "d1",
        "card_type": "discussion",
        "title": "AI That Shaped Your Life",
        "content": "Name a product or decision that was influenced by a machine learning model — in your life, your work, or society. Was the outcome good or bad? What data do you think the model was trained on?",
        "details": {
            "discussionGoal": "ML is not abstract — it makes decisions affecting real people every day. Connecting the theory to real experiences builds critical awareness of both the power and the risks.",
            "followUp": "If you could train an ML model on any dataset to solve any problem in your field — what would it predict? What data would you need? What could go wrong?",
        },
        "points": 15,
        "order": 8,
    },
    {
        "card_id": "a2",
        "card_type": "action",
        "title": "End-to-End ML Project",
        "content": "Use the Titanic dataset (Kaggle). Predict survival. Include: data exploration (3 insights), feature engineering (create 1 new feature), train 2 models, compare F1 scores, and state which you would deploy and why.",
        "details": {
            "timeLimit": "45 minutes",
            "expectedOutput": "Python notebook or script with all steps labeled. 3 EDA insights. 1 engineered feature. 2 trained models. F1 comparison table. Final recommendation with reasoning.",
            "instructorTip": "Titanic is available via: import seaborn as sns; df = sns.load_dataset('titanic')\nEngineer features: family_size = SibSp + Parch + 1. Fill missing Age with median. Encode Sex as 0/1.\nCompare: RandomForestClassifier vs LogisticRegression.",
        },
        "points": 25,
        "order": 9,
    },
    {
        "card_id": "p1",
        "card_type": "power",
        "title": "Model Challenge",
        "content": "Play this card: post your model's accuracy on any dataset. Others must beat it using the same dataset and any algorithm. The person with the highest F1 score by end of week explains their approach.",
        "details": {
            "usageRule": "Post: dataset name, your algorithm, your F1 score. Others train their own models and report results. At the end of the week, the top scorer walks through what they did differently.",
            "learningEffect": "Competition accelerates ML learning faster than solo projects. Seeing that someone achieved 88% F1 vs your 72% on the same data — then learning how — is the fastest route to improving.",
        },
        "points": 0,
        "order": 10,
    },
]


class Command(BaseCommand):
    help = "Seed: Machine Learning for Beginners"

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

        ar_file = Path(__file__).parent / "seed_c32_ar.json"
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
