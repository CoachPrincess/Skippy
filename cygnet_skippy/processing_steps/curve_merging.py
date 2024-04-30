import pandas as pd
from cygnet_skippy.utils.exceptions import exception_handler

@exception_handler()
def merge_curves(las_df : pd.DataFrame, curve_parent: str) -> pd.DataFrame:
    '''
    This function merges curves that are numerical extensions of the provided curve_parent.
    eg. las_df.columns.to_list() = ['COL','COL:1','COL:2']
    '''

    # ensure consistent case
    las_df.columns = [x.upper() for x in las_df.columns]
    curve_parent = curve_parent.upper()

    cols = las_df.head().columns.to_list()

    # if a parent curve exits, we assume it is the result of expert merging
    select_flag = curve_parent in [col for col in cols]
    
    # TODO ensure this is sorted into acceding order [COL1,COL2,COL3 etc]
    delete_list = [c for c in cols if curve_parent in c and c != curve_parent]

    # merge behaviour 
    if not select_flag:
        # the result of this loop is a single updated column with the curve_parent as the string
        for i, _ in enumerate(delete_list):
            if i==0:
                result = las_df[delete_list[i]].combine_first(las_df[delete_list[i+1]])

            if i>0 and i < len(delete_list)-1:
                result = result.combine_first(las_df[delete_list[i+1]])

        las_df[curve_parent] = result
    
    # delete all matching columns with the exeption of the curve_parent
    las_df.drop(delete_list, axis=1, inplace=True)
    return las_df