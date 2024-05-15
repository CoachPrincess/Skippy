import pandas as pd
from typing import List
import re
import lasio
from cygnet_skippy.utils.exceptions import KnownException
from cygnet_skippy.utils.exceptions import exception_handler

def merge_curve_family(las_df : pd.DataFrame, mergeable_list: List[str]) -> pd.Series:
    '''
    This function merges curves that are numerical extensions of the provided curve_parent.
    eg. las_df.columns.to_list() = ['COL','COL:1','COL:2']
    '''
    result = pd.Series(dtype='float64')
    
    # the result of this loop is a single updated column with the curve_parent as the string
    for i, _ in enumerate(mergeable_list):
        if i == 0:
            result = las_df[mergeable_list[i]].combine_first(las_df[mergeable_list[i+1]])

        if i>0 and i < len(mergeable_list)-1:
            result = result.combine_first(las_df[mergeable_list[i+1]])

    return result

@exception_handler()
def correct_curves(las : lasio.LASFile, config : dict):
    # extract the dataframe and config
    alias_config = config["meta_alias"]
    # ensure consistent column case
    las_df = las.df().copy(deep=True)
    las_df.columns = [x.upper() for x in las_df.columns]
    cols = las_df.columns.to_list()
        
    # perform the modifications
    final_columns = []
    for parent_list in alias_config.values():
        for parent in parent_list:

            curve_parent = parent.upper()
            re_string = f'^{curve_parent}[:-_]?[0-9]+$'
            p = re.compile(re_string)

            # TODO make sure this list is in correct order
            mergeable_list = [c for c in cols if p.match(c)!=None and c != curve_parent]

            # if the parent exists select and drop all other cols
            if curve_parent in cols:
                selected_col = las_df[curve_parent]
                final_columns.append(selected_col)
            
            # there are columns that are mergable
            if curve_parent not in cols and len(mergeable_list) > 1:
                merged_column = merge_curve_family(las_df, mergeable_list)
                merged_column.rename(curve_parent,inplace=True)
                final_columns.append(merged_column)

            # if there are child columns but only one of them (ie no merge)
            if curve_parent not in cols and len(mergeable_list) == 1:
                selected_col = las_df[mergeable_list[0]]
                final_columns.append(selected_col)

            else:
                KnownException('Curve parent not present.')
                
    result_df = pd.concat(final_columns,axis=1)  
    
    for curve in las.curves[:]:
        las.delete_curve(curve.mnemonic)
        
    las.set_data_from_df(result_df)
    
    return(las)