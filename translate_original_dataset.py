# Translate and standardize OpenCart labels 

import pandas as pd

# Load the original data 
df = pd.read_csv("data/raw/Order Status History.csv", dtype=str,
                 keep_default_na=False, encoding="utf-8-sig")
result = df.copy()

# Translate order statuses
status = {'Με αντικαταβολή': 'Cash on Delivery',
 'Παραδόθηκε στην Courier': 'Handed Over to Courier',
 'Πληρωμένη': 'Paid',
 'Εκκρεμής': 'Pending',
 'Ακυρωμένη': 'Cancelled',
 'Ολοκληρωμένη': 'Completed',
 'Κατάσταση #0': 'Status #0',
 'Προς τροποποίηση/επεξεργασία': 'Awaiting Modification/Processing',
 'Σε επεξεργασία': 'Processing',
 'Επιστροφή': 'Returned',
 'Αποτυχημένη': 'Failed',
 'Canceled Reversal': 'Cancelled Reversal'}
result["Order Status"] = df["Order Status"].map(status)

# Translate and standardize payment methods 
result["Payment Method"] = None
payment_rules = {
    "Αντικαταβολή|Cash On Delivery": "Cash on Delivery",
    "Πιστωτική|Credit or Debit": "Credit/Debit Card",
    "PayPal": "PayPal",
    "Pay with Klarna|Πληρωμή με Klarna": "Klarna",
    "Πληρωμή στο κατάστημα|Cash On Pickup": "Cash On Pickup",
    "Τραπεζική Κατάθεση|Bank Transfer": "Bank Transfer",
    "Δωρεάν Αγορά|Free Checkout": "Free Checkout"
}
for pattern, category in payment_rules.items():
    matches = df["Payment Method"].str.contains(pattern, case=False)
    result.loc[matches & result["Payment Method"].isna(), "Payment Method"] = category

# Extract weight 
result["Shipping Weight (kg)"] = df["Shipping Method"].str.extract(
    r"(?:Βάρος|Weight):\s*([0-9.]+)kg", expand=False).fillna("")

# Remove HTML tags and weight descriptions
shipping_labels = df["Shipping Method"].str.replace(r"<[^>]*>", "", regex=True)
shipping_labels = shipping_labels.str.replace(
    r"\s*\((?:Βάρος|Weight):[^)]*\)", "", regex=True).str.strip()
shipping_labels.loc[shipping_labels.str.startswith("BOX NOW Lockers |")] = "BOX NOW Lockers"

# Map the cleaned shipping labels 
shipping = {'Greece': 'Greece',
 'Ελλάδα': 'Greece',
 'ΑCS Courier': 'ACS Courier',
 'EΛΤΑ Courier': 'ELTA Courier',
 'Έξοδα Αποστολής': 'Shipping Charges',
 'Παραλαβή από το κατάστημα (Ξάνθη)': 'Pickup From Store',
 'Παραλαβή από το κατάστημα': 'Pickup From Store',
 'Pickup From Store': 'Pickup From Store',
 'Δωρεάν Αποστολή': 'Free Shipping',
 'Cyprus': 'Cyprus',
 'Σταθερή Χρέωση Αποστολής': 'Standard Shipping',
 'ACS Courier (Κύπρος)': 'ACS Courier (Cyprus)',
 '': 'Unknown',
 'BOX NOW Lockers': 'BOX NOW Lockers'}
result["Shipping Method"] = shipping_labels.map(shipping)

# Check that all labels were mapped and original records were preserved
columns = ["Order Status", "Payment Method", "Shipping Method"]
assert not result[columns].isna().any().any()
assert len(result) == len(df)
assert result["Order Status"].nunique() == df["Order Status"].nunique()
unchanged = ["Order ID", "Order History ID", "Timestamp", "Order Creation Date", "Order Total"]
assert result[unchanged].equals(df[unchanged])

# Record transformations
audit = []
for column in columns:
    pairs = pd.DataFrame({"Original Label": df[column],
                          "Standardized Label": result[column]})
    counts = pairs.value_counts().reset_index(name="Event Count")
    counts.insert(0, "Attribute", column)
    audit.append(counts)

# Save the translated log and mapping audit
result.to_csv(
    "data/processed/Translated_Order_History.csv",
    index=False,
    encoding="utf-8-sig"
)

pd.concat(audit, ignore_index=True).to_csv(
    "data/audit/Label_Mapping_Audit.csv",
    index=False,
    encoding="utf-8-sig"
)
print("Events:", len(result))
print("Cases:", result["Order ID"].nunique())
print("Weight present:", result["Shipping Weight (kg)"].ne("").sum())
