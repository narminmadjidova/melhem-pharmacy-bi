let
    Source = Csv.Document(File.Contents(DataFolder & "fact_receipts_hour.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"date_key", Int64.Type}, {"pharmacy_code", type text}, {"hour", Int64.Type}, {"receipts", Int64.Type},
        {"loyalty_receipts", Int64.Type}
    }, "en-US")
in
    Typed
