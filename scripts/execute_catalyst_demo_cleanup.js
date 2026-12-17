const authNeeds = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default;
const endpoints = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/endpoints');
const API = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/internal/api').default;

async function runCleanup() {
  authNeeds();
  console.log('Authentication initialized successfully.');

  const orgId = '60091639007';
  const pollsProjectId = '80167000000039001';
  const goonProjectId = '80167000000041010';

  console.log('\n======================================================');
  console.log('STAGE 1: CLEANING DEMO PROJECT (Polls: 80167000000039001)');
  console.log('======================================================');

  // 1. Delete Functions in Polls
  const functionIds = [
    { name: 'data_populate', id: '80167000000034014' },
    { name: 'poll_service', id: '80167000000034006' },
    { name: 'poll_service_java', id: '80167000000034011' }
  ];

  for (const envName of ['Development', 'Production']) {
    console.log(`\nChecking functions in Polls env: ${envName}...`);
    try {
      const funcApi = await endpoints.functionsAPI({ projectId: pollsProjectId, env: envName, org: orgId });
      for (const fn of functionIds) {
        try {
          console.log(`Deleting function ${fn.name} (${fn.id})...`);
          await funcApi.delete(fn.id);
          console.log(`Successfully deleted function ${fn.name}`);
        } catch (e) {
          console.log(`Function ${fn.name} delete note: ${e.message || e}`);
        }
      }
    } catch (e) {
      console.log(`Function API in env ${envName} error: ${e.message || e}`);
    }
  }

  // 2. Delete Web Client Hosting History in Polls
  for (const envName of ['Development', 'Production']) {
    console.log(`\nChecking web client in Polls env: ${envName}...`);
    try {
      const clientApi = await endpoints.clientAPI({ projectId: pollsProjectId, env: envName, org: orgId });
      const history = await clientApi.getAllHistory();
      if (history && history.length > 0) {
        for (const item of history) {
          const histId = item.id || item.deployment_id || item.version;
          try {
            console.log(`Deleting web client version: ${histId}...`);
            await clientApi.delete(histId);
            console.log(`Successfully deleted web client version ${histId}`);
          } catch (e) {
            console.log(`Web client delete note: ${e.message || e}`);
          }
        }
      }
    } catch (e) {
      console.log(`Client API in env ${envName} error: ${e.message || e}`);
    }
  }

  // 3. Delete Filestore Folder in Polls
  for (const envName of ['Development', 'Production']) {
    try {
      const fsApi = await endpoints.filestoreAPI({ projectId: pollsProjectId, env: envName, org: orgId });
      const folders = await fsApi.getAllFolders();
      if (folders && folders.length > 0) {
        for (const folder of folders) {
          try {
            console.log(`Deleting folder ${folder.folder_name || folder.name} (${folder.id})...`);
            const res = await new API({ env: envName, envId: orgId }).delete(`/baas/v1/project/${pollsProjectId}/folder/${folder.id}`);
            console.log(`Folder delete result:`, res.status);
          } catch (e) {
            console.log(`Folder delete note: ${e.message || e}`);
          }
        }
      }
    } catch (e) {
      console.log(`Filestore check in env ${envName} note: ${e.message || e}`);
    }
  }

  // 4. Delete Datastore Tables in Polls
  for (const envName of ['Development', 'Production']) {
    try {
      const dsApi = await endpoints.datastoreAPI({ projectId: pollsProjectId, env: envName, org: orgId });
      const tables = await dsApi.getAllTables();
      if (tables && tables.length > 0) {
        for (const table of tables) {
          try {
            console.log(`Deleting table ${table.table_name || table.name} (${table.id})...`);
            const res = await new API({ env: envName, envId: orgId }).delete(`/baas/v1/project/${pollsProjectId}/table/${table.id}`);
            console.log(`Table delete result:`, res.status);
          } catch (e) {
            console.log(`Table delete note: ${e.message || e}`);
          }
        }
      }
    } catch (e) {
      console.log(`Datastore check in env ${envName} note: ${e.message || e}`);
    }
  }

  // 5. Try deleting the Polls project container if supported by API
  try {
    console.log(`\nAttempting project-level delete for Polls (${pollsProjectId})...`);
    const projRes = await new API({ envId: orgId }).delete(`/baas/v1/project/${pollsProjectId}`);
    console.log(`Project delete result:`, projRes.status, projRes.body);
  } catch (e) {
    console.log(`Project container delete note: ${e.message || e}`);
  }

  console.log('\n======================================================');
  console.log('STAGE 2: CLEANING REDUNDANT APPSAILS (GO-ON: 80167000000041010)');
  console.log('======================================================');

  // Redundant dummy AppSails on GO-ON:
  const dummyAppSails = [
    { name: 'AppSail', id: '80167000000046005' },
    { name: 'GO-ON', id: '80167000000047006' },
    { name: 'GO-ON-App', id: '80167000000049003' }
  ];

  for (const app of dummyAppSails) {
    try {
      console.log(`Attempting remote delete for AppSail [${app.name}] (ID: ${app.id})...`);
      const res = await new API({ env: 'Development', envId: orgId }).delete(`/baas/v1/project/${goonProjectId}/appsail/${app.id}`);
      console.log(`AppSail [${app.name}] delete response:`, res.status, res.body);
    } catch (e) {
      console.log(`AppSail [${app.name}] remote delete note: ${e.message || e}`);
    }
  }

  console.log('\n======================================================');
  console.log('CLEANUP ACTIONS COMPLETED.');
  console.log('======================================================');
}

runCleanup().catch((err) => {
  console.error('Fatal cleanup error:', err);
  process.exit(1);
});
