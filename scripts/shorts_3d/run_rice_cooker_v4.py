"""Rice cooker entry point for the shared product workflow."""
from shot_render import HERE
from run_product import cli, run

PLAN = HERE / 'rice_v4.json'
SLUG = 'rice-cooker-v4'


def pictures(preview=False):
    return run(PLAN, preview=preview, pictures_only=True)


if __name__ == '__main__':
    cli(PLAN)
