let
    Source = Csv.Document(File.Contents(DataFolder & "fact_target_month.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // one row per pharmacy and month; date_key is the first day of the month
    Typed = Table.TransformColumnTypes(Headers, {
        {"date_key", Int64.Type}, {"pharmacy_code", type text}, {"net_sales_target", Currency.Type}
    }, "en-US")
in
    Typed
