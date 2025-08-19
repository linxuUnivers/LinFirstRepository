from config.config import get_config


def get_static_url(file_name: str, file_type: str, buz: str or None = None) -> str:
    urls_config: dict = get_config('STATIC_URLS')
    support_formats = urls_config.keys()
    if file_type not in support_formats:
        raise ValueError(f'support type are {support_formats}, but {file_type} is given.')
    host: str = get_config("STATIC_HOST", "")
    path: str = ''
    for support_format in urls_config.keys():
        if support_format == file_type:
            path = urls_config.get(support_format)
            break
    if path.endswith('='):
        path = path.replace('=', '')
    url: str = f'{host}{path}={file_name}'
    if buz is not None:
        url = url + f'&business={buz}'
    return url


if __name__ == '__main__':
    print(get_static_url('abc.docx', 'doc'))
    print(get_static_url('abc.png', 'image', 'qual'))