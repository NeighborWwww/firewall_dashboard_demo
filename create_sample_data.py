#!/usr/bin/env python3
"""Create sample firewall request Excel files for testing."""

import random
import openpyxl
from openpyxl import Workbook
import os

def generate_random_ip(ip_class='A'):
    """Generate a random IP address or CIDR based on class."""
    if ip_class == 'A':
        # Class A: 10.x.x.x
        return f"10.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"
    elif ip_class == 'B':
        # Class B: 172.16.x.x - 172.31.x.x
        return f"172.{random.randint(16,31)}.{random.randint(0,255)}.{random.randint(1,254)}"
    return "192.168.1.1"

def generate_random_cidr(ip_class='A'):
    """Generate a random CIDR block."""
    if ip_class == 'A':
        return f"10.{random.randint(0,255)}.{random.randint(0,255)}.0/24"
    elif ip_class == 'B':
        return f"172.{random.randint(16,31)}.{random.randint(0,255)}.0/24"
    return "192.168.1.0/24"

def create_firewall_request(filename, num_sources, num_destinations, source_class, dest_class):
    """Create a firewall request Excel file."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Firewall Request"
    
    # Headers
    headers = ['source', 'destination', 'port', 'comment']
    ws.append(headers)
    
    # Generate sources
    sources = []
    for i in range(num_sources):
        if random.random() > 0.7:  # 30% chance of CIDR
            sources.append(generate_random_cidr(source_class))
        else:
            sources.append(generate_random_ip(source_class))
    
    # Generate destinations with sites
    sites = ['site:NJ', 'site:XH', 'site:JJ']
    destinations = []
    for i in range(num_destinations):
        if random.random() > 0.7:  # 30% chance of CIDR
            dest_ip = generate_random_cidr(dest_class)
        else:
            dest_ip = generate_random_ip(dest_class)
        site = random.choice(sites)
        destinations.append((dest_ip, site))
    
    # Create all combinations (sources x destinations)
    records = []
    for source in sources:
        for dest_ip, site in destinations:
            port = f"{random.choice([80, 443, 22, 3306, 8080, 8443])}"
            if random.random() > 0.8:
                port = f"{random.randint(1000, 9999)}-{random.randint(10000, 65535)}"
            comment = f"Access from {source} to {site}"
            records.append((source, dest_ip, port, comment))
    
    # Shuffle records to make it more realistic
    random.shuffle(records)
    
    # Write to Excel
    for record in records:
        ws.append(record)
    
    # Save the file
    wb.save(filename)
    print(f"Created: {filename} with {len(records)} records ({num_sources} sources x {num_destinations} destinations)")

def main():
    """Generate multiple sample firewall request files."""
    output_dir = "sample_requests"
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate 5 sample files with different configurations
    samples = [
        # (num_sources, num_destinations, source_class, dest_class)
        (3, 5, 'A', 'B'),   # A to B
        (5, 4, 'B', 'A'),   # B to A
        (2, 6, 'A', 'B'),   # A to B
        (4, 3, 'B', 'A'),   # B to A
        (3, 4, 'A', 'B'),   # A to B
    ]
    
    for i, (num_src, num_dst, src_class, dst_class) in enumerate(samples, 1):
        # Generate 8-digit random number for filename
        rand_num = ''.join([str(random.randint(0, 9)) for _ in range(8)])
        filename = f"{output_dir}/SR{rand_num}-FSR_form.xlsx"
        
        direction = "A_to_B" if src_class == 'A' else "B_to_A"
        create_firewall_request(filename, num_src, num_dst, src_class, dst_class)
    
    print(f"\nGenerated {len(samples)} sample firewall request files in '{output_dir}/' directory")

if __name__ == "__main__":
    main()
