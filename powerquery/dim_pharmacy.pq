let
    Source = Csv.Document(File.Contents(DataFolder & "dim_pharmacy.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"pharmacy_code", type text}, {"pharmacy_name", type text}, {"city", type text}, {"district", type text},
        {"site_type", type text}, {"floor_area_m2", Int64.Type}, {"opened_on", type date},
        {"like_for_like_2025", type text}
    }, "en-US")
in
    Typed
