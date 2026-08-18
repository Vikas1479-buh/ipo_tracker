"""
seed.py
Populates the database with demo IPOs, an admin user, and sample subscription
data so the app is immediately explorable. Run with: python seed.py
"""

from datetime import date, timedelta
from app import create_app
from app.extensions import db
from app.models import User, IPO, Subscription, FinancialStatement, NewsArticle

app = create_app("development")

DEMO_IPOS = [
    dict(
        company_name="Nimbus Cloud Technologies", sector="Information Technology", exchange="NSE,BSE",
        ipo_type="Mainboard", status="open",
        issue_open_date=date.today() - timedelta(days=1), issue_close_date=date.today() + timedelta(days=2),
        listing_date=None, price_band_low=412, price_band_high=435, issue_price=None, face_value=2,
        lot_size=34, min_investment=14790, max_invesement=None, issue_size_cr=1250.5, fresh_issue_cr=800,
        offer_for_sale_cr=450.5, retail_quota_pct=35, qib_quota_pct=50, nii_quota_pct=15,
        registrar="Kfin Technologies", lead_manager="ICICI Securities, Kotak Mahindra Capital",
        description="Nimbus Cloud Technologies provides enterprise cloud infrastructure and managed DevOps services to mid-market companies across South Asia.",
        pros="Market leader in managed Kubernetes services\nRecurring revenue model with 92% retention\nProfitable for 3 consecutive years",
        cons="High customer concentration in top 10 clients\nIntense competition from global hyperscalers\nRegulatory changes in data localization could raise costs",
        objects_of_issue="Repayment of borrowings\nFunding working capital requirements\nGeneral corporate purposes",
        gmp=68, expected_listing_price=495, listing_gain_pct=None, current_market_price=None,
    ),
    dict(
        company_name="Solaris Green Energy", sector="Renewable Energy", exchange="NSE",
        ipo_type="Mainboard", status="upcoming",
        issue_open_date=date.today() + timedelta(days=5), issue_close_date=date.today() + timedelta(days=8),
        listing_date=None, price_band_low=210, price_band_high=225, issue_price=None, face_value=10,
        lot_size=66, min_investment=14850, issue_size_cr=980, fresh_issue_cr=980, offer_for_sale_cr=0,
        retail_quota_pct=35, qib_quota_pct=50, nii_quota_pct=15,
        registrar="Link Intime India", lead_manager="Axis Capital, JM Financial",
        description="Solaris Green Energy develops and operates utility-scale solar and wind power projects with a current operating capacity of 1.2 GW.",
        pros="Long-term PPAs with state utilities\nFast-growing renewable capacity\nGovernment policy tailwinds",
        cons="Capital-intensive with high debt levels\nExposure to interest rate fluctuations\nExecution risk on under-construction projects",
        objects_of_issue="Investment in subsidiary for capacity expansion\nRepayment of certain borrowings\nGeneral corporate purposes",
        gmp=22, expected_listing_price=240, listing_gain_pct=None, current_market_price=None,
    ),
    dict(
        company_name="Vantage Retail Ventures", sector="Consumer Retail", exchange="NSE,BSE",
        ipo_type="Mainboard", status="listed",
        issue_open_date=date.today() - timedelta(days=40), issue_close_date=date.today() - timedelta(days=37),
        listing_date=date.today() - timedelta(days=32), price_band_low=145, price_band_high=152,
        issue_price=152, face_value=5, lot_size=98, min_investment=14896,
        issue_size_cr=610, fresh_issue_cr=350, offer_for_sale_cr=260,
        retail_quota_pct=35, qib_quota_pct=50, nii_quota_pct=15,
        registrar="Bigshare Services", lead_manager="SBI Capital Markets",
        description="Vantage Retail Ventures operates a chain of 340+ value-fashion stores across tier-2 and tier-3 Indian cities.",
        pros="Strong same-store sales growth\nAsset-light franchise expansion model\nDeep tier-2/3 city penetration",
        cons="Thin operating margins typical of value retail\nSeasonal demand fluctuations\nInventory management risk",
        objects_of_issue="Store network expansion\nDebt repayment\nBrand marketing initiatives",
        gmp=18, expected_listing_price=170, listing_gain_pct=14.47, current_market_price=178.2,
    ),
    dict(
        company_name="Quantum Diagnostics Labs", sector="Healthcare", exchange="NSE",
        ipo_type="SME", status="listed",
        issue_open_date=date.today() - timedelta(days=70), issue_close_date=date.today() - timedelta(days=67),
        listing_date=date.today() - timedelta(days=62), price_band_low=88, price_band_high=92,
        issue_price=92, face_value=10, lot_size=1200, min_investment=110400,
        issue_size_cr=42, fresh_issue_cr=42, offer_for_sale_cr=0,
        retail_quota_pct=50, qib_quota_pct=0, nii_quota_pct=50,
        registrar="Cameo Corporate Services", lead_manager="Hem Securities",
        description="Quantum Diagnostics Labs runs a network of 60 pathology and diagnostic imaging centers across northern India.",
        pros="High-margin diagnostic testing segment\nExpanding branch network\nStrong brand recall regionally",
        cons="SME-scale liquidity risk post-listing\nRegional concentration\nCompetition from national diagnostic chains",
        objects_of_issue="Setting up new diagnostic centers\nPurchase of equipment\nWorking capital",
        gmp=35, expected_listing_price=125, listing_gain_pct=32.6, current_market_price=138,
    ),
    dict(
        company_name="Ironclad Industrial Fabrications", sector="Industrials", exchange="BSE",
        ipo_type="Mainboard", status="closed",
        issue_open_date=date.today() - timedelta(days=6), issue_close_date=date.today() - timedelta(days=3),
        listing_date=date.today() + timedelta(days=4), price_band_low=310, price_band_high=326,
        issue_price=326, face_value=10, lot_size=46, min_investment=14996,
        issue_size_cr=875, fresh_issue_cr=500, offer_for_sale_cr=375,
        retail_quota_pct=35, qib_quota_pct=50, nii_quota_pct=15,
        registrar="Kfin Technologies", lead_manager="Motilal Oswal, Edelweiss Financial",
        description="Ironclad Industrial Fabrications manufactures precision-engineered steel structures for infrastructure and energy clients.",
        pros="Strong order book visibility (18 months)\nDiversified end-industry exposure\nEstablished export relationships",
        cons="Cyclical demand tied to capex cycles\nRaw material price volatility\nWorking capital intensive operations",
        objects_of_issue="Capacity expansion at existing facility\nDebt repayment\nGeneral corporate purposes",
        gmp=45, expected_listing_price=365, listing_gain_pct=None, current_market_price=None,
    ),
    dict(
        company_name="Bluewave FinTech Solutions", sector="Financial Services", exchange="NSE,BSE",
        ipo_type="Mainboard", status="upcoming",
        issue_open_date=date.today() + timedelta(days=12), issue_close_date=date.today() + timedelta(days=15),
        listing_date=None, price_band_low=520, price_band_high=548, issue_price=None, face_value=2,
        lot_size=27, min_investment=14796, issue_size_cr=2100, fresh_issue_cr=1200, offer_for_sale_cr=900,
        retail_quota_pct=35, qib_quota_pct=50, nii_quota_pct=15,
        registrar="Link Intime India", lead_manager="Goldman Sachs, Kotak Mahindra Capital, Axis Capital",
        description="Bluewave FinTech Solutions provides a digital lending and payments infrastructure platform used by over 200 banks and NBFCs.",
        pros="Platform used by 200+ financial institutions\nHigh revenue visibility via multi-year contracts\nExpanding into SEA markets",
        cons="Regulatory scrutiny on digital lending norms\nDependence on key banking partners\nRich valuation relative to peers",
        objects_of_issue="Technology infrastructure investment\nInternational expansion\nGeneral corporate purposes",
        gmp=95, expected_listing_price=640, listing_gain_pct=None, current_market_price=None,
    ),
]


def run():
    with app.app_context():
        db.create_all()

        if not User.query.filter_by(email="admin@example.com").first():
            admin = User(full_name="Platform Admin", email="admin@example.com", role="admin")
            admin.set_password("Admin@12345")
            db.session.add(admin)
            print("Created admin user -> admin@example.com / Admin@12345")

        if not User.query.filter_by(email="demo@example.com").first():
            demo = User(full_name="Demo Investor", email="demo@example.com", role="user")
            demo.set_password("Demo@12345")
            db.session.add(demo)
            print("Created demo user -> demo@example.com / Demo@12345")

        db.session.commit()

        created = 0
        for data in DEMO_IPOS:
            data.pop("max_invesement", None)
            if IPO.query.filter_by(company_name=data["company_name"]).first():
                continue
            ipo_obj = IPO(**data)
            ipo_obj.slug = ipo_obj.generate_slug()
            db.session.add(ipo_obj)
            db.session.flush()

            # Add a couple of subscription snapshots for open/closed/listed IPOs
            if data["status"] in ("open", "closed", "listed"):
                db.session.add(Subscription(ipo_id=ipo_obj.id, day_number=1, retail_times=1.2, qib_times=0.4, nii_times=0.8, overall_times=0.9))
                db.session.add(Subscription(ipo_id=ipo_obj.id, day_number=2, retail_times=3.4, qib_times=1.8, nii_times=2.6, overall_times=2.7))
                db.session.add(Subscription(ipo_id=ipo_obj.id, day_number=3, retail_times=6.8, qib_times=4.2, nii_times=5.9, overall_times=5.6))

            # Add 2 years of demo financials for listed IPOs
            if data["status"] == "listed":
                db.session.add(FinancialStatement(
                    ipo_id=ipo_obj.id, fiscal_year="FY23",
                    revenue_cr=float(data["issue_size_cr"]) * 0.9, profit_cr=float(data["issue_size_cr"]) * 0.08,
                    assets_cr=float(data["issue_size_cr"]) * 1.6, net_worth_cr=float(data["issue_size_cr"]) * 0.7,
                    borrowings_cr=float(data["issue_size_cr"]) * 0.35, cash_flow_cr=float(data["issue_size_cr"]) * 0.1,
                    eps=8.4, pe_ratio=22.1, roe_pct=14.2, roce_pct=17.5, dividend_pct=8,
                ))
                db.session.add(FinancialStatement(
                    ipo_id=ipo_obj.id, fiscal_year="FY24",
                    revenue_cr=float(data["issue_size_cr"]) * 1.15, profit_cr=float(data["issue_size_cr"]) * 0.11,
                    assets_cr=float(data["issue_size_cr"]) * 1.85, net_worth_cr=float(data["issue_size_cr"]) * 0.85,
                    borrowings_cr=float(data["issue_size_cr"]) * 0.3, cash_flow_cr=float(data["issue_size_cr"]) * 0.14,
                    eps=11.2, pe_ratio=19.6, roe_pct=16.8, roce_pct=20.1, dividend_pct=10,
                ))
            created += 1

        db.session.commit()
        print(f"Seeded {created} IPO(s). Total IPOs in DB: {IPO.query.count()}")

        # Demo news articles
        if NewsArticle.query.count() == 0:
            ipo_map = {i.company_name: i for i in IPO.query.all()}
            demo_articles = [
                dict(
                    title="Nimbus Cloud Technologies IPO opens today — here's what to know",
                    category="Market Update", is_trending=True,
                    summary="The ₹1,250 crore issue opens for subscription with a price band of ₹412–₹435.",
                    content="Nimbus Cloud Technologies' IPO opened for public subscription today, with a price band set at ₹412–₹435 per share. The issue comprises a fresh issue of ₹800 crore and an offer for sale of ₹450.5 crore. Analysts note strong grey market premium ahead of the opening, reflecting healthy investor demand in the enterprise cloud infrastructure space.",
                    ipo="Nimbus Cloud Technologies",
                ),
                dict(
                    title="Vantage Retail Ventures lists at 14% premium over issue price",
                    category="Listing", is_trending=True,
                    summary="Shares debuted at ₹174 against the issue price of ₹152, delivering solid listing-day gains.",
                    content="Vantage Retail Ventures made a strong stock market debut, listing at a premium of roughly 14% over its issue price of ₹152. The value-fashion retailer's shares have continued to trade above the issue price in subsequent sessions, reflecting investor confidence in its tier-2/3 city expansion strategy.",
                    ipo="Vantage Retail Ventures",
                ),
                dict(
                    title="GMP trends: what grey market premium tells investors ahead of listing",
                    category="GMP", is_trending=False,
                    summary="A primer on how to read (and not over-read) grey market premium signals before an IPO lists.",
                    content="Grey market premium (GMP) is an unofficial, unregulated indicator of the price at which IPO shares change hands before listing. While a rising GMP often correlates with strong listing-day demand, it is not a guarantee of performance — GMP can swing sharply in the days before listing based on broader market sentiment, and has no bearing on long-term fundamentals.",
                    ipo=None,
                ),
                dict(
                    title="SEBI tightens disclosure norms for SME IPOs",
                    category="Regulatory", is_trending=False,
                    summary="New rules aim to improve transparency around related-party transactions in small and mid-cap issues.",
                    content="Market regulator SEBI has introduced additional disclosure requirements for companies going public on SME platforms, particularly around related-party transactions and promoter shareholding lock-ins. The move follows increased retail participation in SME IPOs over the past two years.",
                    ipo=None,
                ),
                dict(
                    title="Quantum Diagnostics Labs subscribed 5.6x on final day",
                    category="Subscription", is_trending=False,
                    summary="Retail and NII categories drove strong demand as the SME issue closed heavily oversubscribed.",
                    content="Quantum Diagnostics Labs' IPO closed with an overall subscription of 5.6 times, led by strong retail and non-institutional investor demand. The diagnostic chain's issue was well received amid growing interest in healthcare-adjacent SME listings.",
                    ipo="Quantum Diagnostics Labs",
                ),
                dict(
                    title="Bluewave FinTech Solutions announces IPO price band",
                    category="Market Update", is_trending=False,
                    summary="The fintech infrastructure provider set its price band at ₹520–₹548 ahead of a ₹2,100 crore issue.",
                    content="Bluewave FinTech Solutions has announced a price band of ₹520–₹548 per share for its upcoming ₹2,100 crore IPO. The digital lending and payments platform, which serves over 200 banks and NBFCs, plans to use proceeds for technology infrastructure investment and international expansion.",
                    ipo="Bluewave FinTech Solutions",
                ),
            ]
            for a in demo_articles:
                related_ipo = ipo_map.get(a.pop("ipo"))
                article = NewsArticle(
                    title=a["title"], category=a["category"], summary=a["summary"],
                    content=a["content"], is_trending=a["is_trending"],
                    ipo_id=related_ipo.id if related_ipo else None,
                )
                article.slug = article.generate_slug()
                db.session.add(article)
            db.session.commit()
            print(f"Seeded {len(demo_articles)} news article(s).")


if __name__ == "__main__":
    run()
