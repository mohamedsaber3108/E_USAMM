"""
Script to add swagger_fake_view checks to all ViewSets
"""

import re
import os

files_to_fix = [
    "api/analytics/views.py",
    "api/careers/views.py",
    "api/gamification/views.py",
    "api/notifications/views.py",
]

pattern = re.compile(
    r'(    def get_queryset\(self\):.*?\n(?:        """.*?"""\n)?)(        return )',
    re.DOTALL,
)

replacement = r'\1        if getattr(self, "swagger_fake_view", False):\n            return \2MODEL\3.objects.none()\n\2'

for file_path in files_to_fix:
    full_path = os.path.join("m:/E-USAM/backend", file_path)

    if not os.path.exists(full_path):
        print(f"Skipping {file_path} - not found")
        continue

    with open(full_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Find model names in each get_queryset method
    queryset_methods = re.findall(
        r"def get_queryset\(self\):.*?return (\w+)\.objects", content, re.DOTALL
    )

    print(f"\n{file_path}:")
    print(f"  Found {len(queryset_methods)} get_queryset methods")

    # Add swagger_fake_view checks
    modified = False
    for model_name in set(queryset_methods):
        # Pattern to find get_queryset without swagger_fake_view check
        pattern = rf'(    def get_queryset\(self\):.*?""".*?"""\n)(        return {model_name}\.objects)'

        if "swagger_fake_view" not in content or content.count(
            "swagger_fake_view"
        ) < len(queryset_methods):
            replacement_text = rf'\1        if getattr(self, "swagger_fake_view", False):\n            return {model_name}.objects.none()\n\2'
            new_content = re.sub(pattern, replacement_text, content, flags=re.DOTALL)

            if new_content != content:
                content = new_content
                modified = True
                print(f"  ✓ Added check for {model_name}")

    if modified:
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"  ✅ Updated {file_path}")
    else:
        print(f"  ⏭️  Already fixed or no changes needed")

print("\n✅ Done!")
