import json
from cygnet_skippy.processing_steps.las_formatting import safe_read_las
from cygnet_skippy.processing_steps.curve_merging import correct_curves
from cygnet_skippy.processing_steps.metadata_correction import correct_meta_data


if __name__=='__main__':
    # load the config
    config_path = r'cygnet_skippy\config_mods_v1.json'
    f = open(config_path)
    config = json.load(f)
    file_path = ''
    las1 = safe_read_las(file_path)
    las2 = correct_curves(las1, config)
    las3 = correct_meta_data(las2, config)

    print('Proceessing Success')