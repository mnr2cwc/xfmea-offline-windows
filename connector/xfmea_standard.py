"""Standard FMEA column projections for Windows RSDB."""
_COLUMNS = {
    "rsProject": "ProjectID Nm IsDeleted FMEAStructureTypeID",
    "fmHierarchy": "ProjectID HID ParentID Lvl Nm Dsc Nr Ver Supplier Indx Comments",
    "fmHierarchyAnalysis": "ProjectID HID AnalysisID IsLinked",
    "fmAnalysis": "ProjectID AnalysisID SourceHID AnalysisType Nm",
    "fmFunction": "AnalysisID FunctionID Dsc Req Indx ShortDsc Comments",
    "fmFailure": "AnalysisID FunctionID FailureID Dsc Mechanism Indx ShortDsc Comments",
    "fmEffect": ("AnalysisID FailureID EffectID CauseID Indx IsGrouped Dsc ShortDsc "
                 "LocalDsc NextDsc EffectsOfFailure SevInit SevRev SevMSRInit SevMSRRev Comments"),
    "fmEffectGrouped": "EffectID GroupedEffectID Indx Dsc SevInit SevRev SevMSRInit SevMSRRev",
    "fmCause": "AnalysisID FailureID CauseID EffectID Indx Dsc ShortDsc Comments OccInit DetInit OccRev DetRev",
}


_USER_TEXT = {f"ut{i}": f"UT{i}" for i in range(1, 6)}
for _table in ("fmHierarchy", "fmFunction", "fmFailure", "fmEffect", "fmCause"):
    _COLUMNS[_table] += " " + " ".join(_USER_TEXT.values())
