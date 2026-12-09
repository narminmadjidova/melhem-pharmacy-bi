let
    Source = Csv.Document(File.Contents(DataFolder & "fact_sales_day.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"date_key", Int64.Type}, {"pharmacy_code", type text}, {"sku", Int64.Type}, {"units", Int64.Type},
        {"gross_amount", Currency.Type}, {"discount_amount", Currency.Type}, {"net_amount", Currency.Type},
        {"cost_amount", Currency.Type}
    }, "en-US")
in
    Typed
