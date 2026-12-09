let
    Source = Csv.Document(File.Contents(DataFolder & "dim_product.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // prices use a decimal point; with an Azerbaijani or Russian locale they would be read as text without "en-US"
    Typed = Table.TransformColumnTypes(Headers, {
        {"sku", Int64.Type}, {"product_name", type text}, {"therapy_area", type text}, {"product_group", type text},
        {"brand", type text}, {"is_generic", type text}, {"rx_only", type text},
        {"list_price_2024", Currency.Type}, {"list_price_2025", Currency.Type}, {"unit_cost_2024", Currency.Type}
    }, "en-US")
in
    Typed
