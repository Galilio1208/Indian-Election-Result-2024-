🗳️ India General Elections 2024 – SQL Data Analysis Project
📊 Project Overview

This project performs a comprehensive SQL-based analysis of the India General Elections 2024 dataset.

The objective is to analyze seat distribution, party performance, alliance dominance (NDA vs I.N.D.I.A vs OTHER), candidate-level vote breakdown, and state-wise electoral trends using advanced SQL queries.

The project demonstrates strong skills in relational database querying, joins, aggregations, window functions, CTEs, and business-focused data analysis.

🎯 Business Objectives

Determine total seats available and won

Analyze state-wise seat distribution

Compare performance of political alliances (NDA, I.N.D.I.A, OTHER)

Identify winning and runner-up candidates

Analyze EVM vs Postal vote distribution

Evaluate constituency-level and state-level electoral insights

🗂 Database Schema

The dataset consists of the following relational tables:

states – State-level metadata

statewise_results – State and constituency mapping

constituencywise_results – Winning results by constituency

constituencywise_details – Candidate-level vote details

partywise_results – Party-level performance summary

The schema follows a normalized relational structure with proper foreign key relationships.

🛠 SQL Concepts Used

SELECT statements

INNER JOIN operations

GROUP BY & ORDER BY

Aggregate Functions (COUNT, SUM)

CASE Statements

Window Functions (ROW_NUMBER)

Common Table Expressions (CTE)

Subqueries

Conditional Aggregation

Table Alteration & Updates

📈 Key Analysis Performed
1️⃣ Total Seats Analysis

Calculated total number of parliamentary constituencies.

Computed state-wise seat distribution.

2️⃣ Alliance Performance Analysis

Categorized parties into:

NDA

I.N.D.I.A

OTHER

Compared total seats won by each alliance.

State-wise alliance dominance breakdown.

3️⃣ Party Performance

Identified seats won by each party.

Ranked parties based on electoral success.

4️⃣ Candidate-Level Insights

Winning candidate details with vote margin.

Runner-up analysis using CTE & ROW_NUMBER.

Top candidates by EVM votes (Top 10).

Vote margin evaluation per constituency.

5️⃣ Vote Distribution Analysis

EVM vs Postal vote comparison.

Total votes by state.

Candidate-level vote composition.

6️⃣ State-Specific Deep Dive (Example: Maharashtra)

Total Seats

Total Candidates

Total Parties

Total Votes (EVM + Postal)

Breakdown of EVM vs Postal votes

🔎 Key Insights

Alliance-based seat aggregation provides clear dominance trends.

Window functions enable efficient identification of winners and runner-ups.

Vote composition analysis highlights the impact of EVM vs Postal voting.

State-level segmentation reveals political concentration patterns.

Structured joins allow multi-level electoral performance analysis.


💡 What This Project Demonstrates

✔ Advanced SQL Query Writing
✔ Data Aggregation & Grouping
✔ Relational Database Understanding
✔ CTE & Window Function Usage
✔ Political Data Analysis
✔ Business-Oriented Data Interpretation

👨‍💻 Author

Saurabh Malik
Data Analyst | SQL | Python | Power BI
