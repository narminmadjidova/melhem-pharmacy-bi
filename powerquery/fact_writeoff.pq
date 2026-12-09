let
    Source = Csv.Document(File.Contents(DataFolder & "fact_writeoff.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"date_key", Int64.Type}, {"pharmacy_code", type text}, {"sku", Int64.Type}, {"reason", type text},
        {"units", Int64.Type}, {"cost_amount", Currency.Type}
    }, "en-US")
in
    Typed
