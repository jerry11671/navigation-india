import React, { useEffect, useState } from "react";
import axios from "axios";
import { format } from 'date-fns';
import { useAuth } from "../../AuthContext";

const BASE_STEPS = [
  { label: "Order Placed", key: "orderUpdate", dateField: "paymentDate" },
  { label: "Dispatched", key: "dispatchUpdate", dateField: "dispatchDate" },
  { label: "Delivered", key: "deliverUpdate", dateField: "deliverDate" },
];

const Stepper = ({ orderId }) => {
  const { apipath } = useAuth();
  const [currentStep, setCurrentStep] = useState(-1);
  const [steps, setSteps] = useState(() =>
    BASE_STEPS.map((step) => ({ ...step, date: null }))
  );

  useEffect(() => {
    const getCurrentStep = (order) => {
      for (let i = BASE_STEPS.length - 1; i >= 0; i--) {
        if (order[BASE_STEPS[i].key] && order[BASE_STEPS[i].key].length > 0) return i;
      }
      return -1;
    };

    const getStepDate = (order, stepKey, dateField) => {
      if (order[stepKey] && order[stepKey].length > 0) {
        return format(new Date(order[stepKey][0][dateField]), 'dd MMM yyyy');
      }
      return "N/A";
    };

    const fetchOrderDetails = async () => {
      try {
        const token = localStorage.getItem('token');
        if (token) {
          const response = await axios.get(`${apipath}/order/orderdetails/${orderId}`, {
            headers: { Authorization: `Bearer ${token}` }
          });
          const order = response.data;
          setCurrentStep(getCurrentStep(order));
          setSteps(BASE_STEPS.map((step) => ({
            ...step,
            date: getStepDate(order, step.key, step.dateField)
          })));
        } else {
          console.error("No token found");
        }
      } catch (error) {
        console.error("Error fetching order details", error);
      }
    };

    fetchOrderDetails();
  }, [apipath, orderId]);

  return (
    <div className="order-tracker">
      {steps.map((step, index) => (
        <div key={index} className="step">
          <div className={`circle ${index <= currentStep ? "complete" : ""}`}>
            {index <= currentStep ? "✓" : ""}
          </div>
          <div className={`label ${index <= currentStep ? "complete" : ""}`}>
            {step.label}
            {/* <br /> */}
            <span className={`date ${index <= currentStep ? "complete" : ""}`}>
              {step.date}
            </span>
          </div>
          {index < steps.length - 1 && (
            <div className={`line-container`}>
              <div
                className={`line ${index < currentStep ? "complete" : ""}`}
              ></div>
            </div>
          )}
        </div>
      ))}
    </div>
  );
};

export default Stepper;
