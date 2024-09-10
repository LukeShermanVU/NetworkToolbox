def netbeez_decom():
    def log_to_console(message):
        print(f"<script>console.log('{message}');</script>")

    log_to_console("Running NetBeez decom")

    import requests
    import datetime
    import json

    secrets_path = "resources/credentials/secrets.json"

    API_HOSTNAME = "netbeez.vuhl.root.mrc.local"

    with open(secrets_path, 'r') as json_file:
        data = json.load(json_file)
    API_TOKEN = None
    for entry in data:
        if entry.get("name") == "netbeez":
            API_TOKEN = entry.get('token')
            break

    NUMBER_OF_DAYS = 15
    LAST_ACTIVE_TS = int((datetime.datetime.now() - datetime.timedelta(days=NUMBER_OF_DAYS)).timestamp() * 1000)  

    def get_non_active_agents():
        url = f"https://{API_HOSTNAME}/agents?type=beta&filter[active]=false&filter[active_ts][operator]=<&filter[active_ts][value]={LAST_ACTIVE_TS}&filter[category]=remote_worker_agent"
        headers = {"Authorization": f"Bearer {API_TOKEN}"}

        response = requests.get(url, headers=headers, verify=False)
        response_data = response.json()

        if response.status_code == 200:
            return response_data.get("data", [])
        else:
            log_to_console("Error getting non-active agents:")
            log_to_console(response_data)
            return []

    def delete_agent(agent_id):
        url = f"https://{API_HOSTNAME}/agents/{agent_id}?type=beta"
        headers = {"Authorization": f"Bearer {API_TOKEN}"}

        response = requests.delete(url, headers=headers, verify=False)

        if response.status_code == 204:
            log_to_console(f"Agent with ID {agent_id} deleted successfully.")
        else:
            log_to_console(f"Error deleting agent with ID {agent_id}: {response.text}")

    non_active_agents = get_non_active_agents()

    if not non_active_agents:
        log_to_console(f"No non-active agents found with active_ts < {LAST_ACTIVE_TS}.")
    else:
        log_to_console(f"Found {len(non_active_agents)} non-active agents:")
        for agent in non_active_agents:
            log_to_console(f"Removing {agent}")
            agent_id = agent.get("id")
            if agent_id:
                delete_agent(agent_id)

netbeez_decom()
