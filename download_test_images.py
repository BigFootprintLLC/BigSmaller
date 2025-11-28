#!/usr/bin/env python3
"""
Download test images for BigSmaller development and testing.

This script downloads sample PNG and JPEG images from public sources
(Unsplash, Lorem Picsum) for testing the compression tool.
"""

import requests
import sys
from pathlib import Path


TEST_IMAGES = [
    # Unsplash Source (free, no attribution required for testing)
    {
        "name": "landscape.jpg",
        "url": "https://picsum.photos/1920/1080.jpg",
        "description": "Random landscape photo (1920x1080)"
    },
    {
        "name": "portrait.jpg",
        "url": "https://picsum.photos/1080/1920.jpg",
        "description": "Random portrait photo (1080x1920)"
    },
    {
        "name": "square.jpg",
        "url": "https://picsum.photos/1000/1000.jpg",
        "description": "Random square photo (1000x1000)"
    },
    {
        "name": "small.jpg",
        "url": "https://picsum.photos/400/300.jpg",
        "description": "Small test image (400x300)"
    },
    {
        "name": "large.jpg",
        "url": "https://picsum.photos/3840/2160.jpg",
        "description": "Large 4K test image (3840x2160)"
    },
    # PNG test images from public sources
    {
        "name": "sample.png",
        "url": "https://www.w3schools.com/css/img_5terre.jpg",  # Will save as PNG
        "description": "Sample image for PNG conversion"
    },
]

# Additional PNG sources that provide actual PNGs
PNG_SOURCES = [
    {
        "name": "logo_style.png",
        "url": "https://www.google.com/images/branding/googlelogo/2x/googlelogo_color_272x92dp.png",
        "description": "Logo-style PNG with transparency"
    },
]


def download_file(url: str, output_path: Path, description: str = "") -> bool:
    """Download a file from URL to the specified path."""
    try:
        print(f"  Downloading: {output_path.name}")
        if description:
            print(f"    {description}")
        
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()
        
        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        file_size = output_path.stat().st_size
        print(f"    Downloaded: {file_size:,} bytes")
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"    Failed: {e}")
        return False
    except Exception as e:
        print(f"    Error: {e}")
        return False


def create_test_png_from_jpg(jpg_path: Path, png_path: Path) -> bool:
    """Convert a JPEG to PNG for testing PNG compression."""
    try:
        # Try using PIL if available (optional dependency)
        from PIL import Image  # type: ignore[import-not-found]
        img = Image.open(jpg_path)
        img.save(png_path, "PNG")
        print(f"    Converted to PNG: {png_path.name}")
        return True
    except ImportError:
        print("    Note: Install Pillow (pip install Pillow) to generate PNG test images")
        return False
    except Exception as e:
        print(f"    PNG conversion failed: {e}")
        return False


def download_test_images(output_dir: Path = None) -> dict:
    """
    Download test images for BigSmaller testing.
    
    Args:
        output_dir: Directory to save images (default: test_images/)
        
    Returns:
        Dictionary with download results
    """
    if output_dir is None:
        output_dir = Path(__file__).parent / "test_images"
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("BigSmaller Test Image Downloader")
    print("=" * 40)
    print(f"Output directory: {output_dir.absolute()}")
    print()
    
    results = {"success": [], "failed": []}
    
    # Download JPEG test images
    print("Downloading JPEG test images...")
    for img_info in TEST_IMAGES:
        output_path = output_dir / img_info["name"]
        if download_file(img_info["url"], output_path, img_info.get("description", "")):
            results["success"].append(img_info["name"])
        else:
            results["failed"].append(img_info["name"])
    
    print()
    
    # Download PNG test images
    print("Downloading PNG test images...")
    for img_info in PNG_SOURCES:
        output_path = output_dir / img_info["name"]
        if download_file(img_info["url"], output_path, img_info.get("description", "")):
            results["success"].append(img_info["name"])
        else:
            results["failed"].append(img_info["name"])
    
    # Try to create additional PNG test images from downloaded JPEGs
    print()
    print("Creating PNG variants from JPEGs...")
    for jpg_name in ["landscape.jpg", "small.jpg"]:
        jpg_path = output_dir / jpg_name
        if jpg_path.exists():
            png_name = jpg_name.replace(".jpg", ".png")
            png_path = output_dir / png_name
            if create_test_png_from_jpg(jpg_path, png_path):
                results["success"].append(png_name)
    
    print()
    print("=" * 40)
    print("Download Summary")
    print(f"  Successful: {len(results['success'])}")
    print(f"  Failed: {len(results['failed'])}")
    
    if results["failed"]:
        print()
        print("Failed downloads:")
        for name in results["failed"]:
            print(f"  - {name}")
    
    print()
    print("Test images are ready in:", output_dir.absolute())
    print()
    print("To test BigSmaller, run:")
    print(f"  python bigsmaller.py {output_dir.name}")
    
    return results


def main():
    """Main entry point."""
    try:
        import requests
    except ImportError:
        print("Error: 'requests' library is required.")
        print("Install it with: pip install requests")
        sys.exit(1)
    
    if len(sys.argv) > 1:
        output_dir = Path(sys.argv[1])
    else:
        output_dir = None
    
    results = download_test_images(output_dir)
    
    sys.exit(0 if not results["failed"] else 1)


if __name__ == "__main__":
    main()
