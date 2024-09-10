import os
import requests

def download_image_tarball(image_name, output_tar):
    # Define Docker Hub API URL
    api_url = f"https://registry.hub.docker.com/v2/{image_name}/manifests/latest"
    
    # Send GET request to fetch image manifest
    response = requests.get(api_url)
    
    # Check if request was successful
    if response.status_code == 200:
        # Extract the digest of the image
        image_digest = response.json()['config']['digest']
        
        # Construct URL to download the image tarball
        tarball_url = f"https://registry.hub.docker.com/v2/{image_name}/blobs/{image_digest}"
        
        # Send GET request to download the image tarball
        tarball_response = requests.get(tarball_url)
        
        # Check if download was successful
        if tarball_response.status_code == 200:
            # Save the tarball to the specified output file
            with open(output_tar, 'wb') as f:
                f.write(tarball_response.content)
            print(f"Image tarball downloaded successfully to {output_tar}")
        else:
            print(f"Failed to download image tarball. Status code: {tarball_response.status_code}")
    else:
        print(f"Failed to fetch image manifest. Status code: {response.status_code}")

if __name__ == "__main__":
    image_name = "netbeez/nb-agent"
    output_tar = "netbeez.tar"
    download_image_tarball(image_name, output_tar)
