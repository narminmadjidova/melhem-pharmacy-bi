let
    Source = Csv.Document(File.Contents(DataFolder & "dim_date.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // "en-US" so that ISO dates parse the same way whatever the Windows regional settings are
    Typed = Table.TransformColumnTypes(Headers, {
        {"date_key", Int64.Type}, {"date", type date}, {"year", Int64.Type}, {"quarter", type text},
        {"month_no", Int64.Type}, {"month_label", type text}, {"month_start", type date}, {"iso_week", Int64.Type},
        {"weekday_no", Int64.Type}, {"weekday_name", type text}, {"weekend_day", type text},
        {"is_public_holiday", type text}
    }, "en-US")
in
    Typed
