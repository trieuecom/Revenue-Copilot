"""
Generate two synthetic tables that TheLook does not have, and save them
into revenue.duckdb (schema `raw`):

  - ad_spend: daily marketing spend per traffic source, derived from real signups
  - reviews:  5,000 product reviews tied to real delivered orders
"""
import duckdb
import numpy as np
import pandas as pd

DB_PATH = "revenue.duckdb"
SEED = 42          # Same seed -> same random numbers -> same output on every run
N_REVIEWS = 5000   # How many orders get a review

# CAC = Customer Acquisition Cost: how many USD we "pay" for one new user
# coming from each channel. Organic traffic is free, so its CAC is 0.
CAC = {"Search": 4.0, "Facebook": 3.0, "Display": 2.0, "Email": 0.5, "Organic": 0.0}

# Sample review sentences for each language.
#   "good" is used when rating is 3-5 stars, "bad" when rating is 1-2 stars.
COMMENTS = {
    "en": {"good": ["Great quality, fits well", "Fast delivery, love it"],
           "bad": ["Poor quality, returned it", "Size was wrong"]},
    "es": {"good": ["Excelente calidad", "Llegó rápido, me encanta"],
           "bad": ["Mala calidad, lo devolví", "La talla no era correcta"]},
    "fr": {"good": ["Très bonne qualité", "Livraison rapide, parfait"],
           "bad": ["Qualité décevante, renvoyé", "Mauvaise taille"]},
    "de": {"good": ["Tolle Qualität", "Schnelle Lieferung, super"],
           "bad": ["Schlechte Qualität, zurückgeschickt", "Falsche Größe"]},
    "pt": {"good": ["Ótima qualidade", "Chegou rápido, adorei"],
           "bad": ["Qualidade ruim, devolvi", "Tamanho errado"]},
    "zh": {"good": ["质量很好", "发货很快，很喜欢"],
           "bad": ["质量差，已退货", "尺码不对"]},
    "ja": {"good": ["品質が良い", "配送が早くて満足"],
           "bad": ["品質が悪く返品した", "サイズが合わない"]},
    "ko": {"good": ["품질이 좋아요", "배송이 빨라요"],
           "bad": ["품질이 별로라 반품했어요", "사이즈가 안 맞아요"]},
}

# Which language a customer writes in, based on their country.
# Any country not listed here writes in English.
LANG = {"Spain": "es", "Colombia": "es", "France": "fr", "Germany": "de",
        "Austria": "de", "Brasil": "pt", "China": "zh", "Japan": "ja",
        "South Korea": "ko"}

# Probability of giving 1, 2, 3, 4, 5 stars (each list sums to 1.0).
# Customers who returned the order are unhappy -> mostly 1-2 stars.
# Customers who kept the order are happy -> mostly 4-5 stars.
P_RETURNED = [0.35, 0.30, 0.20, 0.10, 0.05]
P_COMPLETE = [0.03, 0.05, 0.12, 0.35, 0.45]


def gen_ad_spend(con, rng) -> pd.DataFrame:
    """One row per (date, traffic_source) with spend, impressions and clicks."""

    # Step 1: count how many users signed up each day from each channel.
    # Example row: date=2024-03-01, traffic_source=Search, signups=37
    df = con.sql("""
        SELECT CAST(created_at AS DATE) AS date, traffic_source, COUNT(*) AS signups
        FROM raw.users
        GROUP BY ALL
    """).df()  
    n = len(df)

    # Step 2: look up the CAC of each row's channel (unknown channel -> $1)
    cac = df["traffic_source"].map(CAC).fillna(1.0)

    # Step 3: random multiplier around 1.0 (roughly 0.85-1.15, capped to 0.5-1.5).
    # Without it, spend would be exactly signups x CAC, which looks fake.
    noise = rng.normal(1.0, 0.15, n).clip(0.5, 1.5)

    # Step 4: spend = signups x CAC x noise
    # Example: 37 x 4.0 x 1.08 = 159.84 USD
    df["spend_usd"] = (df["signups"] * cac * noise).round(2)

    # Step 5: impressions = times the ad was shown.
    # Each $1 buys 80-200 impressions (i.e. ~$5-12 per 1,000 impressions).
    # Example: 159.84 x 150 = 23,976
    df["impressions"] = (df["spend_usd"] * rng.uniform(80, 200, n)).astype(int)

    # Step 6: clicks = 1-4% of impressions (the click-through rate).
    # Example: 23,976 x 0.025 = 599.4 -> 599 (astype(int) rounds down)
    df["clicks"] = (df["impressions"] * rng.uniform(0.01, 0.04, n)).astype(int)

    return df.drop(columns="signups")  # signups was only needed for the math, so drop here


def gen_reviews(con, rng) -> pd.DataFrame:
    """One review per sampled order: rating, comment, language, review date."""

    # Step 1: pick 5,000 random orders that actually reached the customer
    # (Complete or Returned). Join users to know the customer's country.
    # If delivered_at is missing, fall back to the order's created_at.
    # The WHERE + JOIN run inside `eligible` first, and SAMPLE picks from
    # that filtered result -> 5,000 orders out of ~43,665 eligible ones.
    # (SAMPLE at the end of a plain SELECT runs before WHERE/JOIN in DuckDB,
    # which is why it used to sample from all ~124,837 orders instead.)
    df = con.sql(f"""
        WITH eligible AS (
            SELECT o.order_id, o.user_id, o.status, u.country,
                   COALESCE(o.delivered_at, o.created_at) AS delivered_at
            FROM raw.orders o
            JOIN raw.users u ON o.user_id = u.id
            WHERE o.status IN ('Complete', 'Returned')
        )
        SELECT * FROM eligible
        USING SAMPLE {N_REVIEWS} ROWS (reservoir, {SEED})
    """).df()
    n = len(df)

    # Step 2: give each order a 1-5 star rating.
    # Picks 0-4 using the probabilities above -> 1-5 stars.
    returned = df["status"].eq("Returned")  # True / False per order
    df["rating"] = [rng.choice(5, p=P_RETURNED if r else P_COMPLETE) + 1 for r in returned]

    # Step 3: pick the customer's language from their country.
    df["language"] = df["country"].map(LANG).fillna("en")

    # Step 4: pick a random sentence in that language that matches the rating.
    # Example: Spain + 1 star -> "Mala calidad, lo devolví"
    df["comment"] = [
        rng.choice(COMMENTS[lang]["bad" if rating < 3 else "good"])
        for lang, rating in zip(df["language"], df["rating"])
    ]

    # Step 5: customers write the review 1-14 days after delivery.
    # returns value from 1..14.
    df["review_at"] = pd.to_datetime(df["delivered_at"]) + pd.to_timedelta(
        rng.integers(1, 15, n), unit="D"
    )

    # Step 6: number the reviews 1, 2, 3... and keep only the final columns.
    df["review_id"] = range(1, n + 1)
    return df[["review_id", "order_id", "user_id", "rating",
               "comment", "language", "review_at"]]


def main() -> None:
    rng = np.random.default_rng(SEED)  
    con = duckdb.connect(DB_PATH)

    ad_spend = gen_ad_spend(con, rng)
    reviews = gen_reviews(con, rng)

    # DuckDB can read a pandas DataFrame directly,
    # so "FROM ad_spend" means the ad_spend DataFrame above.
    # CREATE OR REPLACE -> re-running the script overwrites, never duplicates.
    con.execute("CREATE OR REPLACE TABLE raw.ad_spend AS SELECT * FROM ad_spend")
    con.execute("CREATE OR REPLACE TABLE raw.reviews AS SELECT * FROM reviews")

    # Keep ad_spend as a CSV
    ad_spend.to_csv("data/raw/ad_spend.csv", index=False)

    # Sanity check: row counts and how many reviews per star rating
    print(f"ad_spend: {len(ad_spend):,} rows | reviews: {len(reviews):,} rows")
    print(con.sql("SELECT rating, COUNT(*) FROM raw.reviews GROUP BY 1 ORDER BY 1"))
    con.close()


if __name__ == "__main__":
    main()