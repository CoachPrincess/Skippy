SELECt ds.BoreholeId, p.MD, p.TVD,p.Azimuth,p.Inclination, p.Latitude, p.Longitude  FROM DeviationSurveyPoint as p
LEFT JOIN dbo.DeviationSurvey AS ds ON ds.Id = p.DeviationSurveyId;

SELECT w.WellId as UWI_LEGACY, bore.KickOffDate, bore.TDDate, w.Name as WellName, w.Latitude, w.Longitude, w.IsConfidential, ba.BoreholeId, b.Name as Prov,bore.BoreholeId as UWI, sb.Name as LOC
FROM Well as w 
LEFT JOIN dbo.Basin AS b ON b.Id = w.BasinId
LEFT JOIN dbo.SubBasin AS sb ON sb.Id = w.BasinId  
LEFT JOIN dbo.Borehole AS bore ON bore.WellId = w.WellId
LEFT JOIN dbo.BoreholeAliases as ba on ba.BoreholeId = bore.BoreholeId;
