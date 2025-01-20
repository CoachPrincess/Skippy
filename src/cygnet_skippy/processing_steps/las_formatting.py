import lasio
from pathlib import Path
from cygnet_skippy.utils.exceptions import exception_handler, KnownException


@exception_handler()
def safe_read_las(path:str, save = False):

    file = Path(path)
    success = False
    try:
        las = lasio.read(Path(path), engine='normal') 
        success = True
    except:
        KnownException(f'{file.name} - Failed to Read')

    if save and success:
        try:
            save_location = Path("STAGE_0")
            save_location.mkdir(parents=True, exist_ok=True)
            new_name = save_location / file.name
            las.write(str(new_name), version=2.0)
        except Exception as e:
            KnownException(f'{file.name} - Failed to Write {str(e)}')

    if success:
        return las
    if not success:
        return None