const fs = require('fs');
const path = require('path');

const authNeeds = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default;
const endpoints = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/endpoints');

async function run() {
  authNeeds();
  console.log('Authentication initialized successfully.');

  const orgApi = await endpoints.orgAPI();
  const orgs = await orgApi.getAllOrgs();
  const defaultOrg = orgs.find(o => o.is_default) || orgs[0];
  const orgId = defaultOrg ? String(defaultOrg.id) : '60091639007';

  console.log(`Using Org: ${defaultOrg ? defaultOrg.name : 'Unknown'} (${orgId})`);

  const projectApi = await endpoints.projectAPI();
  const projects = await projectApi.getAllProjects();
  console.log(`Found ${projects.length} projects in Catalyst.`);

  const inventory = {
    account: {
      email: 'nexafotech@gmail.com',
      zuid: '60091638716',
      dataCenter: 'in',
      org: defaultOrg
    },
    scanned_at: new Date().toISOString(),
    projects: []
  };

  for (const proj of projects) {
    console.log(`\n==================================================`);
    console.log(`Scanning Project: ${proj.project_name} (${proj.id}) [Type: ${proj.project_type}]`);
    console.log(`==================================================`);

    const projInfo = {
      id: proj.id,
      name: proj.project_name,
      type: proj.project_type,
      created_time: proj.created_time,
      domain: proj.project_domain_details ? proj.project_domain_details.project_domain : null,
      environments_scanned: []
    };

    const envs = proj.env_details && proj.env_details.length > 0
      ? proj.env_details
      : [{ env_name: 'Development', id: 'default' }];

    for (const envItem of envs) {
      const envName = envItem.env_name;
      console.log(`\n--- Environment: ${envName} (ID: ${envItem.id}) ---`);

      const envScan = {
        env_name: envName,
        env_id: envItem.id,
        is_default: envItem.is_default,
        appsail: [],
        functions: [],
        tables: [],
        folders: [],
        client_history: [],
        cache_segments: [],
        queues: [],
        jobpools: [],
        scan_errors: []
      };

      // 1. AppSail
      try {
        const appsailApi = await endpoints.appSailAPI({ projectId: proj.id, env: envName, org: orgId });
        const appsails = await appsailApi.getAllAppsails();
        envScan.appsail = appsails || [];
        console.log(`  * AppSail services: ${envScan.appsail.length}`);
        for (const a of envScan.appsail) {
          console.log(`    - [${a.name}] stack=${a.stack} url=${a.url} status=${a.status}`);
        }
      } catch (e) {
        console.log(`  * AppSail scan: ${e.message || e}`);
        envScan.scan_errors.push({ service: 'AppSail', error: e.message || String(e) });
      }

      // 2. Functions
      try {
        const funcApi = await endpoints.functionsAPI({ projectId: proj.id, env: envName, org: orgId });
        const funcs = await funcApi.getAllFunctions();
        envScan.functions = funcs || [];
        console.log(`  * Functions: ${envScan.functions.length}`);
        for (const f of envScan.functions) {
          console.log(`    - [${f.function_name || f.name}] type=${f.function_type || f.type} id=${f.id}`);
        }
      } catch (e) {
        console.log(`  * Functions scan: ${e.message || e}`);
        envScan.scan_errors.push({ service: 'Functions', error: e.message || String(e) });
      }

      // 3. Datastore tables
      try {
        const dsApi = await endpoints.datastoreAPI({ projectId: proj.id, env: envName, org: orgId });
        const tables = await dsApi.getAllTables();
        envScan.tables = tables || [];
        console.log(`  * Datastore tables: ${envScan.tables.length}`);
        for (const t of envScan.tables) {
          console.log(`    - [${t.table_name || t.name}] id=${t.id} rows=${t.row_count || 'unknown'}`);
        }
      } catch (e) {
        console.log(`  * Datastore scan: ${e.message || e}`);
        envScan.scan_errors.push({ service: 'Datastore', error: e.message || String(e) });
      }

      // 4. Filestore folders
      try {
        const fsApi = await endpoints.filestoreAPI({ projectId: proj.id, env: envName, org: orgId });
        const folders = await fsApi.getAllFolders();
        envScan.folders = folders || [];
        console.log(`  * Filestore folders: ${envScan.folders.length}`);
        for (const f of envScan.folders) {
          console.log(`    - [${f.folder_name || f.name}] id=${f.id}`);
        }
      } catch (e) {
        console.log(`  * Filestore scan: ${e.message || e}`);
        envScan.scan_errors.push({ service: 'Filestore', error: e.message || String(e) });
      }

      // 5. Client Web Hosting
      try {
        const clientApi = await endpoints.clientAPI({ projectId: proj.id, env: envName, org: orgId });
        const history = await clientApi.getAllHistory();
        envScan.client_history = history || [];
        console.log(`  * Client Web Hosting: ${envScan.client_history.length}`);
        for (const h of envScan.client_history) {
          console.log(`    - Deployment ${h.version || h.deployment_id || h.id} status=${h.status}`);
        }
      } catch (e) {
        console.log(`  * Client Hosting scan: ${e.message || e}`);
        envScan.scan_errors.push({ service: 'ClientHosting', error: e.message || String(e) });
      }

      // 6. Cache
      try {
        const cacheApi = await endpoints.cacheAPI({ projectId: proj.id, env: envName, org: orgId });
        const segments = await cacheApi.getAllSegments();
        envScan.cache_segments = segments || [];
        console.log(`  * Cache segments: ${envScan.cache_segments.length}`);
      } catch (e) {
        envScan.scan_errors.push({ service: 'Cache', error: e.message || String(e) });
      }

      // 7. Queue
      try {
        const queueApi = await endpoints.queueAPI({ projectId: proj.id, env: envName, org: orgId });
        const topics = await queueApi.getAllTopics();
        envScan.queues = topics || [];
        console.log(`  * Queue topics: ${envScan.queues.length}`);
      } catch (e) {
        envScan.scan_errors.push({ service: 'Queue', error: e.message || String(e) });
      }

      // 8. Job Scheduling
      try {
        const jobApi = await endpoints.jobScheduling({ projectId: proj.id });
        const pools = await jobApi.getJobpoolDetails();
        envScan.jobpools = pools || [];
        console.log(`  * Job Pools: ${envScan.jobpools.length}`);
      } catch (e) {
        envScan.scan_errors.push({ service: 'JobScheduling', error: e.message || String(e) });
      }

      projInfo.environments_scanned.push(envScan);
    }

    inventory.projects.push(projInfo);
  }

  const reportsDir = path.join(__dirname, '..', 'reports');
  if (!fs.existsSync(reportsDir)) {
    fs.mkdirSync(reportsDir, { recursive: true });
  }

  const outPath = path.join(reportsDir, 'catalyst_resource_inventory.json');
  fs.writeFileSync(outPath, JSON.stringify(inventory, null, 2), 'utf8');
  console.log(`\n==================================================`);
  console.log(`Full Inventory successfully saved to: ${outPath}`);
  console.log(`==================================================`);
}

run().catch((err) => {
  console.error('Fatal execution error:', err);
  process.exit(1);
});
