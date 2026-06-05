import streamlit as st
import google.generativeai as genai
from openai import OpenAI
from PIL import Image
import base64
import json
import pandas as pd
from iptcinfo3 import IPTCInfo
import os

# --- পেজ কনফিগারেশন এবং প্রজেক্টের নাম ---
st.set_page_config(page_title="RaghuStock AI", page_icon="📸", layout="wide")
st.title("📸 RaghuStock AI")
st.markdown("**Your Ultimate Free AI Metadata Generator for Microstock Contributors**")
st.markdown("Generate Title, Description, and Keywords using AI (Gemini, OpenAI, Grok) for free with your own API Key.")

# --- সাইডবার (API Key এবং Settings) ---
st.sidebar.header("⚙️ RaghuStock Settings")
ai_model = st.sidebar.selectbox("Select AI Model", ["Gemini 1.5 Flash (Free)", "OpenAI (GPT-4o-mini)", "Grok Vision"])
api_key = st.sidebar.text_input("Enter your API Key", type="password")

st.sidebar.markdown("---")
st.sidebar.info("🔒 **Privacy First:** Your API key is safe and only used in your browser session. It is not saved on any server.")
st.sidebar.markdown("© 2026 RaghuStock AI")

# --- Helper Function: ইমেজকে Base64 এ কনভার্ট করা ---
def encode_image_to_base64(image_bytes):
    return base64.b64encode(image_bytes).decode('utf-8')

# --- Helper Function: AI থেকে পাওয়া রেজাল্ট JSON এ কনভার্ট করা ---
def extract_json(response_text):
    try:
        clean_text = response_text.replace("```json", "").replace("```", "").strip()
        return json.loads(clean_text)
    except Exception as e:
        st.error("Failed to parse AI response. Please try generating again.")
        return None

# --- মেইন আপলোড সেকশন ---
uploaded_file = st.file_uploader("Upload an Image (JPG/JPEG format recommended)", type=["jpg", "jpeg"])

if uploaded_file is not None:
    # ছবি দেখানো
    img = Image.open(uploaded_file)
    st.image(img, caption="Uploaded Image to RaghuStock AI", width=400)
    image_bytes = uploaded_file.getvalue()

    # প্রম্পট (AI কে যা নির্দেশ দেওয়া হবে)
    prompt = """
    You are an expert microstock contributor. Analyze the image and provide metadata for stock sites like Shutterstock and Adobe Stock.
    Respond ONLY with a valid JSON object in this exact format, nothing else:
    {
      "title": "A short descriptive title within 10-15 words",
      "description": "A descriptive caption for the image",
      "keywords": "keyword1, keyword2, keyword3... (generate exactly 50 relevant keywords separated by commas)"
    }
    """

    if st.button("✨ Generate Metadata with RaghuStock AI"):
        if not api_key:
            st.warning("⚠️ Please enter your API Key in the sidebar first!")
        else:
            with st.spinner("RaghuStock AI is generating perfect metadata for you..."):
                try:
                    metadata_json = None

                    # --- ১. Gemini API Call ---
                    if ai_model == "Gemini 1.5 Flash (Free)":
                        genai.configure(api_key=api_key)
                        model = genai.GenerativeModel('gemini-1.5-flash')
                        response = model.generate_content([prompt, img])
                        metadata_json = extract_json(response.text)

                    # --- ২. OpenAI API Call ---
                    elif ai_model == "OpenAI (GPT-4o-mini)":
                        client = OpenAI(api_key=api_key)
                        base64_image = encode_image_to_base64(image_bytes)
                        response = client.chat.completions.create(
                            model="gpt-4o-mini",
                            messages=[
                                {"role": "user", "content": [
                                    {"type": "text", "text": prompt},
                                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                                ]}
                            ]
                        )
                        metadata_json = extract_json(response.choices[0].message.content)

                    # --- ৩. Grok API Call (xAI) ---
                    elif ai_model == "Grok Vision":
                        client = OpenAI(api_key=api_key, base_url="https://api.x.ai/v1")
                        base64_image = encode_image_to_base64(image_bytes)
                        response = client.chat.completions.create(
                            model="grok-vision-beta",
                            messages=[
                                {"role": "user", "content": [
                                    {"type": "text", "text": prompt},
                                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                                ]}
                            ]
                        )
                        metadata_json = extract_json(response.choices[0].message.content)

                    # সেশন স্টেটে ডেটা সেভ করা
                    if metadata_json:
                        st.session_state['title'] = metadata_json.get('title', '')
                        st.session_state['description'] = metadata_json.get('description', '')
                        st.session_state['keywords'] = metadata_json.get('keywords', '')
                        st.success("Metadata Generated Successfully by RaghuStock AI!")

                except Exception as e:
                    st.error(f"An error occurred: {e}")

    # --- রেজাল্ট এডিটিং এবং এক্সপোর্ট সেকশন ---
    if 'title' in st.session_state:
        st.markdown("### 📝 Edit & Export Metadata")
        
        edited_title = st.text_input("Title (Object Name)", st.session_state['title'])
        edited_desc = st.text_area("Description (Caption)", st.session_state['description'])
        edited_keys = st.text_area("Keywords (Tags)", st.session_state['keywords'])

        col1, col2 = st.columns(2)

        # --- CSV Export ---
        with col1:
            df = pd.DataFrame([{
                "Filename": uploaded_file.name,
                "Description": edited_desc,
                "Keywords": edited_keys
            }])
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download CSV (Shutterstock Format)",
                data=csv,
                file_name=f"RaghuStock_{uploaded_file.name.split('.')[0]}_metadata.csv",
                mime="text/csv"
            )

        # --- IPTC/EXIF Embedding ---
        with col2:
            if st.button("💾 Embed Metadata into Image"):
                temp_filename = "temp_image.jpg"
                with open(temp_filename, "wb") as f:
                    f.write(uploaded_file.getbuffer())

                try:
                    info = IPTCInfo(temp_filename, force=True)
                    info['object name'] = edited_title.encode('utf-8')
                    info['caption/abstract'] = edited_desc.encode('utf-8')
                    
                    keyword_list = [k.strip().encode('utf-8') for k in edited_keys.split(',')]
                    info['keywords'] = keyword_list
                    
                    output_filename = "RaghuStock_Ready_" + uploaded_file.name
                    info.save_as(output_filename)

                    with open(output_filename, "rb") as file:
                        btn = st.download_button(
                            label="🚀 Download Ready-to-Upload Image",
                            data=file,
                            file_name=output_filename,
                            mime="image/jpeg"
                        )
                    st.success("Metadata embedded successfully! You can download it now.")
                    
                    os.remove(temp_filename)
                        
                except Exception as e:
                    st.error(f"Error embedding metadata: {e}")