const fs = require('fs');
const path = require('path');
const { spawn, execSync } = require('child_process');

const authNeeds = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default;
const cred = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/authentication/credential').default;

const baseDir = path.join(__dirname, '..');
const clientDir = path.join(baseDir, 'client');
const webBuildDir = path.join(baseDir, 'mobile', 'build', 'web');
const backupDir = path.join(baseDir, 'backups');
const clientZipPath = path.join(backupDir, 'client_bundle.zip');

function copyDirRecursive(src, dest) {
  if (!fs.existsSync(dest)) {
    fs.mkdirSync(dest, { recursive: true });
  }
  const entries = fs.readdirSync(src, { withFileTypes: true });
  for (const entry of entries) {
    const srcPath = path.join(src, entry.name);
    const destPath = path.join(dest, entry.name);
    if (entry.isDirectory()) {
      copyDirRecursive(srcPath, destPath);
    } else {
      fs.copyFileSync(srcPath, destPath);
    }
  }
}

async function prepareClientFiles() {
  console.log('1. Preparing client directory from mobile/build/web...');
  if (fs.existsSync(clientDir)) {
    fs.rmSync(clientDir, { recursive: true, force: true });
  }
  copyDirRecursive(webBuildDir, clientDir);

  // 2. Create client-package.json
  const clientPackage = {
    name: 'go-on-web',
    version: '2.2.3',
    homepage: 'index.html',
    '404': '404.html'
  };
  fs.writeFileSync(
    path.join(clientDir, 'client-package.json'),
    JSON.stringify(clientPackage, null, 2),
    'utf-8'
  );
  console.log('Created client/client-package.json');

  // 3. Update index.html and create 404.html with <base href="/app/">
  let indexHtml = fs.readFileSync(path.join(clientDir, 'index.html'), 'utf-8');
  indexHtml = indexHtml.replace('<base href="/">', '<base href="/app/">');
  fs.writeFileSync(path.join(clientDir, 'index.html'), indexHtml, 'utf-8');
  fs.writeFileSync(path.join(clientDir, '404.html'), indexHtml, 'utf-8');
  console.log('Updated index.html and created 404.html with <base href="/app/">');

  // 4. Run binary patchers
  execSync('python scripts/patch_web_build_complete.py');
  execSync('python scripts/patch_mf_priority.py');
  execSync('python scripts/patch_html_cleanup.py');
  console.log('Applied binary patches to client/');

  // 5. Update catalyst.json
  const catalystJsonPath = path.join(baseDir, 'catalyst.json');
  let catalystConfig = JSON.parse(fs.readFileSync(catalystJsonPath, 'utf-8'));
  catalystConfig.client = {
    source: 'client'
  };
  fs.writeFileSync(catalystJsonPath, JSON.stringify(catalystConfig, null, 2), 'utf-8');
  console.log('Updated catalyst.json with client section');
}

function zipDirectory(sourceDir, outPath) {
  const pyScript = `import zipfile, os, sys
out = sys.argv[1]
src = sys.argv[2]
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for root, dirs, files in os.walk(src):
        for f in files:
            fp = os.path.join(root, f)
            arcname = os.path.relpath(fp, src).replace('\\\\', '/')
            zf.write(fp, arcname)
print('Zipped successfully')
`;
  const helperPath = path.join(backupDir, 'zip_helper.py');
  fs.writeFileSync(helperPath, pyScript, 'utf-8');
  execSync(`python "${helperPath}" "${outPath}" "${sourceDir}"`);
  const sz = fs.statSync(outPath).size;
  console.log(`Zip created: ${(sz / (1024 * 1024)).toFixed(2)} MB`);
}

async function deployClient() {
  await prepareClientFiles();

  console.log('\n2. Zipping client directory...');
  if (!fs.existsSync(backupDir)) fs.mkdirSync(backupDir, { recursive: true });
  if (fs.existsSync(clientZipPath)) fs.unlinkSync(clientZipPath);
  zipDirectory(clientDir, clientZipPath);

  console.log('\n3. Authenticating with Zoho Catalyst...');
  authNeeds();
  const token = await cred.getAccessToken();

  const projectId = '80167000000041010';
  const orgId = '60091639007';

  console.log('\n4. Uploading client bundle to Catalyst Web Hosting...');
  const args = [
    '--ssl-no-revoke',
    '-s',
    '-v',
    '-X', 'POST',
    '-H', `Authorization: Bearer ${token}`,
    '-H', 'Accept: application/vnd.catalyst.v2+json',
    '-H', 'X-CATALYST-Environment: Development',
    '-H', `CATALYST-ORG: ${orgId}`,
    '-F', `app_zip=@${clientZipPath};type=application/zip`,
    `https://api.catalyst.zoho.in/baas/v1/project/${projectId}/webapp`
  ];

  const startTime = Date.now();
  const child = spawn('curl.exe', args, { stdio: ['ignore', 'pipe', 'pipe'] });

  let stdout = '';
  let stderr = '';

  child.stdout.on('data', (d) => stdout += d.toString());
  child.stderr.on('data', (d) => {
    const text = d.toString();
    stderr += text;
    for (const l of text.split('\n')) {
      if (l.includes('< HTTP/') || l.includes('upload completely sent off') || l.includes('* Connected')) {
        console.log(`[CURL] ${l.trim()}`);
      }
    }
  });

  child.on('close', (code) => {
    const duration = ((Date.now() - startTime) / 1000).toFixed(1);
    console.log(`\nCurl finished with code ${code} in ${duration}s!`);
    console.log('--- RESPONSE ---');
    console.log(stdout);
    if (code !== 0) {
      console.log('--- ERROR ---');
      console.log(stderr);
    }
  });
}

deployClient().catch((err) => {
  console.error('Deployment error:', err);
  process.exit(1);
});
