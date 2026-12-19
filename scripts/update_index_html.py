for path in ['mobile/web/index.html', 'mobile/build/web/index.html']:
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
    if 'goon-webpush.js' not in content:
        content = content.replace(
            '<script src="flutter_bootstrap.js',
            '<script src="goon-webpush.js?v=2.2.2"></script>\n  <script src="flutter_bootstrap.js'
        )
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f'Updated {path}')
    else:
        print(f'Already has goon-webpush.js: {path}')
