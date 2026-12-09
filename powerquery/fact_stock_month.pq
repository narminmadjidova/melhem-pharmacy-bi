let
    Source = Csv.Document(File.Contents(DataFolder & "fact_stock_month.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"date_key", Int64.Type}, {"pharmacy_code", type text}, {"sku", Int64.Type}, {"on_hand_units", Int64.Type},
        {"on_hand_cost", Currency.Type}, {"expiring_90d_units", Int64.Type}
    }, "en-US")
in
    Typed
