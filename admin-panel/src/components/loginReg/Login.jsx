import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import Footer from "../pages/Footer";
import iziToast from "izitoast";
import { useAuth } from "../../AuthContext";

const Login = () => {
  const [showPassword, setShowPassword] = useState(false);

  const handleVisibility = () => {
    setShowPassword(!showPassword);
  };

  const { apipath } = useAuth();
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    identifier: "",
    password: "",
  });

  const handleSubmit = async (event) => {
    event.preventDefault();

    try {
      const response = await fetch(
        "http://localhost:8020/admin/login/",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(formData)
        }
      );

      const result = await response.json();

      if (result.status === "success" && result.data && result.data.token) {
        sessionStorage.setItem("token", result.data.token);

        iziToast.success({
          message: "Login successful",
          position: "topCenter"
        });

        navigate("/command-center");
      } else {
        iziToast.error({
          message: result.message || "Login failed. Please check your credentials.",
          position: "topCenter"
        });
      }
    } catch (error) {
      iziToast.error({
        message: "Error during login. Please try again.",
        position: "topCenter"
      });
    }
  };

  const handleChange = (event) => {
    const { name, value, type, checked } = event.target;
    setFormData((prevData) => ({
      ...prevData,
      [name]: type === "checkbox" ? checked : value,
    }));
  };

  return (
    <>
      {/* Custom simple header with your logo */}
      <div className="w-100 py-3 px-4 d-flex align-items-center" style={{ background: "#fff", borderBottom: "1px solid #eee" }}>
        <img
          src={`${process.env.PUBLIC_URL}/image.png`}
          alt="Company Logo"
          style={{ width: "120px", height: "auto", objectFit: "contain" }}
        />
      </div>

      <div className="container my-5 p-2 bg-login-blue shadow-custom-login rounded-2xl flex flex-wrap">
        <div className="w-full lg:w-6/12">
          <img src="imgs-alu/login.png" alt="" className="w-full" />
        </div>
        <div className="w-full lg:w-1/2 flex flex-col justify-center items-center">
          <div className="flex items-center">
            <div>
              <img src="imgs-alu/waving-hand.png" alt="" />
            </div>
            <h1 className="font-montserrat font-semibold text-[36px] text-m-blue ml-3">
              Admin Login
            </h1>
          </div>
          <p className="font-poppins font-medium text-lg text-dark-gray">
            Please login with your admin credentials
          </p>
          <form className="w-full" onSubmit={handleSubmit}>
            <div className="w-full lg:w-8/12 mx-auto mt-3">
              <label
                className="block font-poppins font-medium text-base mb-1"
              >
                Username
              </label>
              <input
                type="text"
                className="w-full p-2 bg-login-input-blue rounded-[10px] focus:outline-none font-normal font-poppins text-sm text-gray-3"
                value={formData.identifier}
                placeholder="Enter your username or email"
                name="identifier"
                onChange={handleChange}
                required 
              />
            </div>
            <div className="w-full lg:w-8/12 mx-auto my-3">
              <label
                className="block font-poppins font-medium text-base mb-1"
              >
                Password
              </label>
              <div className="flex w-full p-2 bg-login-input-blue rounded-[10px]">
                <input
                  type={showPassword ? "text" : "password"}
                  className="w-full bg-login-input-blue rounded-[10px] focus:outline-none font-normal font-poppins text-sm text-gray-3"
                  placeholder="Enter your password"
                  name="password"
                  value={formData.password}
                  onChange={handleChange}
                  required 
                />
                <span>
                  <i
                    className={`cursor-pointer ${
                      showPassword ? "bi bi-eye-slash" : "bi bi-eye"
                    }`}
                    onClick={handleVisibility}
                  ></i>
                </span>
              </div>
            </div>
            <div className="w-full lg:w-8/12 mx-auto pt-3">
              <button className="w-full py-[10px] bg-m-blue text-white rounded-[10px] text-center font-Poppins text-lg font-medium">
                Login
              </button>
            </div>
          </form>
        </div>
      </div>

      <Footer />
    </>
  );
};

export default Login;