import lasio
from pathlib import Path
import geo_digital_tools as gdt


@gdt.exception_handler()
def safe_read_las(path: str, save=False):

    file = Path(path)
    success = False
    try:
        las = lasio.read(Path(path), engine="normal")
        success = True
    except:
        gdt.KnownException(f"{file.name} - Failed to Read")

    if save and success:
        try:
            save_location = Path("STAGE_0")
            save_location.mkdir(parents=True, exist_ok=True)
            new_name = save_location / file.name
            las.write(str(new_name), version=2.0)
        except Exception as e:
            gdt.KnownException(f"{file.name} - Failed to Write {str(e)}")

    if success:
        return las
    if not success:
        return None
